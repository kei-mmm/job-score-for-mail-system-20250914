"""
メール生成・配信処理
GPT-4o-miniを使用した件名生成とHTML メール配信
"""

import logging
import time
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
import openai
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from jinja2 import Environment, BaseLoader

from app.models.email import DailyEmailQueue, DailyJobPicks
from ..checkpoint_manager import CheckpointManager
from app.core.job_selector import JobSelector

logger = logging.getLogger(__name__)

class EmailProcessor:
    """メール生成・配信プロセッサー"""

    def __init__(self, db: Session, checkpoint_manager: CheckpointManager):
        self.db = db
        self.checkpoint = checkpoint_manager

        # OpenAI設定
        self.openai_client = None
        self._setup_openai_client()

        # メール設定
        self.smtp_config = self._get_smtp_config()

        self.email_stats = {
            'total_queued': 0,
            'subjects_generated': 0,
            'emails_sent': 0,
            'errors': 0,
            'ai_generation_time': 0,
            'email_sending_time': 0
        }

    def _setup_openai_client(self):
        """OpenAIクライアント設定"""
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                openai.api_key = api_key
                self.openai_client = openai
                logger.info("OpenAI クライアント設定完了")
            else:
                logger.warning("OpenAI API キーが設定されていません")

        except Exception as e:
            logger.error(f"OpenAI クライアント設定エラー: {e}")

    def _get_smtp_config(self) -> Dict:
        """SMTP設定取得"""
        return {
            'host': os.getenv('SMTP_HOST', 'localhost'),
            'port': int(os.getenv('SMTP_PORT', '587')),
            'username': os.getenv('SMTP_USERNAME', ''),
            'password': os.getenv('SMTP_PASSWORD', ''),
            'use_tls': os.getenv('SMTP_USE_TLS', 'true').lower() == 'true',
            'from_email': os.getenv('SMTP_FROM_EMAIL', 'noreply@jobmatching.com'),
            'from_name': os.getenv('SMTP_FROM_NAME', '求人マッチング')
        }

    def execute_email_generation_and_delivery(self) -> bool:
        """メール生成・配信実行"""
        try:
            logger.info("メール生成・配信処理開始")

            # 配信キュー取得
            email_queues = self._get_pending_email_queues()
            self.email_stats['total_queued'] = len(email_queues)

            if not email_queues:
                logger.info("配信対象メールがありません")
                return True

            logger.info(f"配信対象メール: {len(email_queues)}件")

            # メール生成・配信
            success = True
            for queue in email_queues:
                try:
                    if self._process_single_email(queue):
                        self.email_stats['emails_sent'] += 1
                    else:
                        self.email_stats['errors'] += 1
                        success = False

                    # 進捗更新
                    self.checkpoint.update_progress(
                        generated_emails=1
                    )

                except Exception as e:
                    logger.error(f"個別メール処理エラー ({queue.queue_id}): {e}")
                    self.email_stats['errors'] += 1
                    success = False

            self._log_email_statistics()
            return success

        except Exception as e:
            logger.error(f"メール生成・配信処理エラー: {e}")
            return False

    def _get_pending_email_queues(self) -> List[DailyEmailQueue]:
        """配信待ちメールキュー取得"""
        try:
            queues = self.db.query(DailyEmailQueue).filter(
                DailyEmailQueue.delivery_date == datetime.now().date(),
                DailyEmailQueue.delivery_status == 'pending'
            ).order_by(DailyEmailQueue.created_at).all()

            return queues

        except Exception as e:
            logger.error(f"配信キュー取得エラー: {e}")
            return []

    def _process_single_email(self, queue: DailyEmailQueue) -> bool:
        """単一メール処理"""
        try:
            # 件名生成
            if not queue.email_subject:
                subject = self._generate_email_subject(queue)
                if subject:
                    queue.email_subject = subject
                    self.email_stats['subjects_generated'] += 1
                else:
                    # フォールバック件名
                    queue.email_subject = self._generate_fallback_subject(queue)

            # HTMLメール生成
            html_content = self._generate_html_email(queue)
            if not html_content:
                logger.error(f"HTML生成失敗: {queue.queue_id}")
                return False

            # メール送信
            sent = self._send_email(queue, html_content)

            # ステータス更新
            if sent:
                queue.delivery_status = 'sent'
                queue.sent_at = datetime.utcnow()
            else:
                queue.delivery_status = 'failed'

            self.db.commit()
            return sent

        except Exception as e:
            logger.error(f"単一メール処理エラー: {e}")
            self.db.rollback()
            return False

    def _generate_email_subject(self, queue: DailyEmailQueue) -> Optional[str]:
        """AI メール件名生成"""
        try:
            if not self.openai_client:
                return None

            start_time = time.time()

            # プロンプト作成
            prompt = self._create_subject_prompt(queue)

            # GPT-4o-mini で件名生成
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": """あなたは求人情報メールの件名作成専門家です。
開封率の高い、魅力的で具体的な件名を生成してください。
- 最大50文字以内
- 絵文字は使用しない
- 地域や職種などの具体的な情報を含める
- 緊急性や特別感を演出
- 1つの件名のみを出力"""
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=100,
                temperature=0.7
            )

            subject = response.choices[0].message.content.strip()

            # 文字数制限チェック
            if len(subject) > 50:
                subject = subject[:47] + "..."

            self.email_stats['ai_generation_time'] += time.time() - start_time

            logger.debug(f"AI件名生成完了: {subject}")
            return subject

        except Exception as e:
            logger.error(f"AI件名生成エラー: {e}")
            return None

    def _create_subject_prompt(self, queue: DailyEmailQueue) -> str:
        """件名生成プロンプト作成"""
        try:
            # TOP5求人情報抽出
            top5_jobs = queue.top5_jobs or []
            job_titles = [job.get('application_name', '') for job in top5_jobs[:3] if job.get('application_name')]

            # 地域情報
            location = queue.user_location or "関東エリア"

            # 新着求人数
            total_jobs = queue.total_job_count or 40

            prompt = f"""
以下の情報から、求人メールの開封率の高い件名を生成してください：

【対象ユーザー】
居住地: {location}

【今回の推薦求人情報】
・総求人数: {total_jobs}件
・主な求人:
{chr(10).join([f"  - {title}" for title in job_titles[:3]])}

【要求事項】
・地域を活かした親しみやすさ
・具体的な職種や特徴を含める
・今すぐ見たくなる魅力的な表現
・50文字以内、絵文字なし

件名を1つ生成してください：
            """

            return prompt

        except Exception as e:
            logger.error(f"プロンプト作成エラー: {e}")
            return ""

    def _generate_fallback_subject(self, queue: DailyEmailQueue) -> str:
        """フォールバック件名生成"""
        try:
            location = queue.user_location or "あなたのエリア"
            job_count = queue.total_job_count or 40

            templates = [
                f"【{location}限定】今週のおすすめ求人{job_count}件をお届け",
                f"{location}エリアの注目求人情報（{job_count}件）",
                f"【求人速報】{location}の人気バイト情報を厳選してお届け",
                f"{location}周辺の最新求人情報{job_count}件",
                f"今すぐ応募！{location}のおすすめバイト特集"
            ]

            # ランダム選択の代わりにハッシュベース選択
            import hashlib
            hash_val = int(hashlib.md5(str(queue.user_id).encode()).hexdigest(), 16)
            selected = templates[hash_val % len(templates)]

            return selected

        except Exception as e:
            logger.error(f"フォールバック件名生成エラー: {e}")
            return "今週のおすすめ求人情報"

    def _generate_html_email(self, queue: DailyEmailQueue) -> Optional[str]:
        """HTMLメール生成"""
        try:
            template = self._get_email_template()

            # テンプレート変数
            template_vars = {
                'user_name': queue.user_name or 'ユーザー',
                'location': queue.user_location or '',
                'subject': queue.email_subject,
                'catchphrase': queue.email_catchphrase or 'あなたにぴったりの求人をご紹介',
                'intro': queue.email_intro or 'こんにちは！今週のおすすめ求人情報をお届けします。',
                'top5_jobs': queue.top5_jobs or [],
                'area_jobs': queue.area_top10_jobs or [],
                'local_jobs': queue.local_top10_jobs or [],
                'special_jobs': queue.special_jobs or [],
                'total_count': queue.total_job_count or 0,
                'mypage_url': queue.mypage_url or '#',
                'unsubscribe_url': queue.unsubscribe_url or '#',
                'current_date': datetime.now().strftime('%Y年%m月%d日')
            }

            # テンプレート処理
            env = Environment(loader=BaseLoader())
            template_obj = env.from_string(template)
            html_content = template_obj.render(**template_vars)

            return html_content

        except Exception as e:
            logger.error(f"HTMLメール生成エラー: {e}")
            return None

    def _generate_six_sections_data(self, queue: DailyEmailQueue) -> Dict:
        """6セクション構造の求人データ生成（JobSelector使用）"""
        try:
            user_id = queue.user_id

            # JobSelectorを使用して40件を選定
            job_selector = JobSelector(self.db, user_id)
            selected_sections = job_selector.select_40_jobs()

            # 6セクション構造に変換
            sections = {
                'editorial_picks': {
                    'title': '編集部厳選！今週の人気バイト',
                    'count': len(selected_sections.get('editorial_picks', [])),
                    'jobs': selected_sections.get('editorial_picks', [])
                },
                'top5': {
                    'title': 'あなたにおすすめ求人TOP5',
                    'count': len(selected_sections.get('top5', [])),
                    'jobs': selected_sections.get('top5', [])
                },
                'regional': {
                    'title': f'{queue.user_location or "地域"}のおすすめ求人',
                    'count': len(selected_sections.get('regional', [])),
                    'jobs': selected_sections.get('regional', [])
                },
                'nearby': {
                    'title': '近場で働ける求人',
                    'count': len(selected_sections.get('nearby', [])),
                    'jobs': selected_sections.get('nearby', [])
                },
                'high_income': {
                    'title': '高収入・特典バイト特集',
                    'count': len(selected_sections.get('high_income', [])),
                    'jobs': selected_sections.get('high_income', [])
                },
                'new': {
                    'title': '新着求人情報',
                    'count': len(selected_sections.get('new', [])),
                    'jobs': selected_sections.get('new', [])
                }
            }

            # 選定統計をログ出力
            total_jobs = sum(section['count'] for section in sections.values())
            logger.info(f"6セクション求人選定完了: 総計{total_jobs}件")

            return sections

        except Exception as e:
            logger.error(f"6セクションデータ生成エラー: {e}")
            return {}

    def _get_email_template(self) -> str:
        """メールHTMLテンプレート取得"""
        return """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ subject }}</title>
    <style>
        body { font-family: 'Hiragino Kaku Gothic Pro', 'ヒラギノ角ゴ Pro W3', Meiryo, メイリオ, Osaka, 'MS PGothic', arial, helvetica, sans-serif; margin: 0; padding: 20px; background-color: #f8f9fa; }
        .container { max-width: 600px; margin: 0 auto; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px 20px; text-align: center; }
        .content { padding: 30px 20px; }
        .section { margin-bottom: 30px; }
        .section-title { font-size: 18px; font-weight: bold; margin-bottom: 15px; color: #333; border-left: 4px solid #667eea; padding-left: 10px; }
        .job-item { border: 1px solid #e9ecef; border-radius: 6px; padding: 15px; margin-bottom: 10px; background: #fafbfc; }
        .job-title { font-weight: bold; font-size: 16px; color: #2c3e50; margin-bottom: 8px; }
        .job-details { font-size: 14px; color: #6c757d; line-height: 1.5; }
        .btn { display: inline-block; background: #667eea; color: white; padding: 12px 24px; text-decoration: none; border-radius: 25px; margin: 10px 5px; }
        .footer { background: #343a40; color: white; padding: 20px; text-align: center; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <!-- ヘッダー -->
        <div class="header">
            <h1>{{ catchphrase }}</h1>
            <p>{{ current_date }} | {{ location }}</p>
        </div>

        <!-- メインコンテンツ -->
        <div class="content">
            <!-- 挨拶 -->
            <div class="section">
                <p>{{ user_name }}さん、{{ intro }}</p>
            </div>

            <!-- TOP5求人 -->
            {% if top5_jobs %}
            <div class="section">
                <div class="section-title">あなたにおすすめ求人TOP5</div>
                {% for job in top5_jobs %}
                <div class="job-item">
                    <div class="job-title">{{ job.application_name or '求人情報' }}</div>
                    <div class="job-details">
                        {{ job.company_name or '' }}<br>
                        給与: {{ job.salary or '応相談' }}<br>
                        勤務地: {{ job.area or '' }}<br>
                        {% if job.features %}特徴: {{ job.features }}{% endif %}
                    </div>
                </div>
                {% endfor %}
            </div>
            {% endif %}

            <!-- 地域別求人 -->
            {% if area_jobs %}
            <div class="section">
                <div class="section-title">{{ location }}おすすめ求人</div>
                {% for job in area_jobs[:5] %}
                <div class="job-item">
                    <div class="job-title">{{ job.application_name or '求人情報' }}</div>
                    <div class="job-details">
                        {{ job.company_name or '' }} | {{ job.salary or '応相談' }}
                    </div>
                </div>
                {% endfor %}
            </div>
            {% endif %}

            <!-- 特別求人 -->
            {% if special_jobs %}
            <div class="section">
                <div class="section-title">高収入・特典バイト特集</div>
                {% for job in special_jobs[:5] %}
                <div class="job-item">
                    <div class="job-title">{{ job.application_name or '求人情報' }}</div>
                    <div class="job-details">
                        {{ job.company_name or '' }} | {{ job.salary or '応相談' }}
                        {% if job.special_benefit %}<br>特典: {{ job.special_benefit }}{% endif %}
                    </div>
                </div>
                {% endfor %}
            </div>
            {% endif %}

            <!-- アクションボタン -->
            <div class="section" style="text-align: center;">
                <a href="{{ mypage_url }}" class="btn">もっと求人を見る</a>
                <a href="{{ mypage_url }}" class="btn">マイページ</a>
            </div>
        </div>

        <!-- フッター -->
        <div class="footer">
            <p>求人マッチングサービス</p>
            <p>このメールは求人情報配信サービスから送信されています。</p>
            <p><a href="{{ unsubscribe_url }}" style="color: #6c757d;">配信停止はこちら</a></p>
        </div>
    </div>
</body>
</html>
        """

    def _send_email(self, queue: DailyEmailQueue, html_content: str) -> bool:
        """メール送信"""
        try:
            start_time = time.time()

            # 本番環境でない場合はログ出力のみ
            if os.getenv('ENVIRONMENT') != 'production':
                logger.info(f"メール送信（テストモード）: {queue.user_id} - {queue.email_subject}")
                return True

            # SMTP設定チェック
            if not self.smtp_config.get('username'):
                logger.warning("SMTP設定が不完全です")
                return False

            # メール作成
            msg = MIMEMultipart('alternative')
            msg['Subject'] = queue.email_subject
            msg['From'] = f"{self.smtp_config['from_name']} <{self.smtp_config['from_email']}>"
            msg['To'] = queue.user_id  # ここでは仮にuser_idをメールアドレスとして使用

            # HTMLパート追加
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)

            # SMTP送信
            with smtplib.SMTP(self.smtp_config['host'], self.smtp_config['port']) as server:
                if self.smtp_config['use_tls']:
                    server.starttls()

                if self.smtp_config['username']:
                    server.login(self.smtp_config['username'], self.smtp_config['password'])

                server.send_message(msg)

            self.email_stats['email_sending_time'] += time.time() - start_time

            logger.debug(f"メール送信完了: {queue.user_id}")
            return True

        except Exception as e:
            logger.error(f"メール送信エラー: {e}")
            return False

    def generate_subjects_batch(self, limit: int = 100) -> Dict:
        """件名バッチ生成（事前生成用）"""
        try:
            logger.info(f"件名バッチ生成開始: {limit}件")

            # 件名未生成のキュー取得
            queues = self.db.query(DailyEmailQueue).filter(
                DailyEmailQueue.delivery_date == datetime.now().date(),
                DailyEmailQueue.email_subject.is_(None)
            ).limit(limit).all()

            generated_count = 0
            error_count = 0

            for queue in queues:
                try:
                    subject = self._generate_email_subject(queue)
                    if subject:
                        queue.email_subject = subject
                        generated_count += 1
                    else:
                        queue.email_subject = self._generate_fallback_subject(queue)
                        error_count += 1

                except Exception as e:
                    logger.error(f"個別件名生成エラー: {e}")
                    queue.email_subject = self._generate_fallback_subject(queue)
                    error_count += 1

            self.db.commit()

            result = {
                'processed': len(queues),
                'generated': generated_count,
                'fallback': error_count
            }

            logger.info(f"件名バッチ生成完了: {result}")
            return result

        except Exception as e:
            logger.error(f"件名バッチ生成エラー: {e}")
            self.db.rollback()
            return {'error': str(e)}

    def _log_email_statistics(self):
        """メール統計のログ出力"""
        stats = self.email_stats
        logger.info("=== メール生成・配信統計 ===")
        logger.info(f"配信キュー数: {stats['total_queued']}")
        logger.info(f"件名生成数: {stats['subjects_generated']}")
        logger.info(f"送信成功数: {stats['emails_sent']}")
        logger.info(f"エラー数: {stats['errors']}")
        logger.info(f"AI生成時間: {stats['ai_generation_time']:.2f}秒")
        logger.info(f"送信時間: {stats['email_sending_time']:.2f}秒")

    def get_email_statistics(self) -> Dict:
        """メール統計取得"""
        return self.email_stats.copy()

    def generate_six_section_email_preview(self, user_id: str) -> Dict:
        """6セクションメールのプレビュー生成（テスト用）"""
        try:
            # ダミーキューオブジェクト作成
            from collections import namedtuple
            DummyQueue = namedtuple('DummyQueue', [
                'user_id', 'user_name', 'user_location', 'email_subject',
                'email_catchphrase', 'email_intro', 'mypage_url', 'unsubscribe_url'
            ])

            dummy_queue = DummyQueue(
                user_id=user_id,
                user_name='テストユーザー',
                user_location='東京都',
                email_subject='【東京都限定】今週のおすすめ求人40件をお届け',
                email_catchphrase='あなたにぴったりの求人をご紹介',
                email_intro='こんにちは！今週のおすすめ求人情報をお届けします。',
                mypage_url='#',
                unsubscribe_url='#'
            )

            # 6セクションデータ生成
            sections_data = self._generate_six_sections_data(dummy_queue)

            # 統計情報
            total_jobs = sum(len(section['jobs']) for section in sections_data.values())

            return {
                'sections': sections_data,
                'total_jobs': total_jobs,
                'preview_html': self._generate_html_email(dummy_queue)
            }

        except Exception as e:
            logger.error(f"6セクションプレビュー生成エラー: {e}")
            return {'error': str(e)}