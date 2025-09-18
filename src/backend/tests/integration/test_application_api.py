import pytest
import json
from httpx import AsyncClient
from app.main import app
from app.core.security import create_access_token
from app.models import Job, Company, Occupation, Prefecture, City, Application, User
from app.models.enums import EmploymentType, ApplicationStatus, Status
from datetime import datetime, timedelta
from unittest.mock import patch, AsyncMock


@pytest.mark.asyncio
class TestApplicationAPI:
    """応募管理API統合テスト"""

    @pytest.fixture
    async def client(self):
        async with AsyncClient(app=app, base_url="http://testserver") as ac:
            yield ac

    @pytest.fixture
    async def authenticated_user_token(self, client, test_user):
        token = create_access_token(subject=str(test_user.user_id))
        return token

    @pytest.fixture
    async def test_job(self, db):
        """テスト用求人データ"""
        company = Company(
            company_id=1,
            company_name="テスト株式会社",
            industry_category="IT・通信",
            employee_count="100-299人",
            capital=10000000,
            business_outline="ソフトウェア開発",
            website_url="https://test-company.com",
            status=Status.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(company)

        prefecture = db.query(Prefecture).first()
        city = db.query(City).filter_by(prefecture_id=prefecture.prefecture_id).first()
        occupation = db.query(Occupation).first()

        job = Job(
            job_id=1,
            company_id=company.company_id,
            title="フルスタックエンジニア",
            description="フルスタックエンジニアの募集です",
            employment_type=EmploymentType.FULL_TIME,
            prefecture_id=prefecture.prefecture_id,
            city_id=city.city_id,
            station_name="テスト駅",
            salary_min=3000000,
            salary_max=5000000,
            salary_description="年俸",
            work_hours="9:00-18:00",
            break_time="12:00-13:00",
            vacation_days="土日祝",
            benefits="社会保険完備",
            qualification_required="プログラミング経験2年以上",
            qualification_preferred="フルスタック開発経験",
            application_method="Web応募",
            selection_process="書類選考→面接",
            contact_info="hr@test-company.com",
            occupation_id=occupation.occupation_id,
            status=Status.ACTIVE,
            is_featured=False,
            views_count=0,
            applications_count=0,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            expires_at=datetime.now() + timedelta(days=30)
        )
        db.add(job)
        db.commit()
        return job

    async def test_apply_to_job_success(self, client, authenticated_user_token, test_job):
        """求人応募成功テスト"""
        application_data = {
            "cover_letter": "この度、フルスタックエンジニアの募集に応募させていただきます。",
            "resume_url": "https://example.com/resume.pdf"
        }

        response = await client.post(
            f"/api/v1/jobs/{test_job.job_id}/apply",
            json=application_data,
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["job_id"] == test_job.job_id
        assert data["cover_letter"] == application_data["cover_letter"]
        assert data["resume_url"] == application_data["resume_url"]
        assert data["status"] == ApplicationStatus.APPLIED.value

    async def test_apply_to_job_already_applied(self, client, authenticated_user_token, test_job, test_user, db):
        """既に応募済みの求人への応募テスト"""
        # 既存の応募を作成
        existing_application = Application(
            application_id=1,
            job_id=test_job.job_id,
            user_id=test_user.user_id,
            cover_letter="既存の応募",
            resume_url="https://example.com/resume.pdf",
            status=ApplicationStatus.APPLIED,
            applied_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(existing_application)
        db.commit()

        application_data = {
            "cover_letter": "再度応募します。",
            "resume_url": "https://example.com/resume.pdf"
        }

        response = await client.post(
            f"/api/v1/jobs/{test_job.job_id}/apply",
            json=application_data,
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 400
        error_data = response.json()
        assert error_data["detail"] == "Already applied to this job"

    async def test_apply_to_job_not_found(self, client, authenticated_user_token):
        """存在しない求人への応募テスト"""
        application_data = {
            "cover_letter": "応募文",
            "resume_url": "https://example.com/resume.pdf"
        }

        response = await client.post(
            "/api/v1/jobs/99999/apply",
            json=application_data,
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 404
        error_data = response.json()
        assert error_data["detail"] == "Job not found"

    async def test_apply_to_job_expired(self, client, authenticated_user_token, test_job, db):
        """期限切れ求人への応募テスト"""
        # 求人を期限切れにする
        test_job.expires_at = datetime.now() - timedelta(days=1)
        db.commit()

        application_data = {
            "cover_letter": "期限切れ求人への応募",
            "resume_url": "https://example.com/resume.pdf"
        }

        response = await client.post(
            f"/api/v1/jobs/{test_job.job_id}/apply",
            json=application_data,
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 400
        error_data = response.json()
        assert error_data["detail"] == "Job application period has expired"

    async def test_apply_to_job_invalid_data(self, client, authenticated_user_token, test_job):
        """無効なデータでの応募テスト"""
        test_cases = [
            {},  # 必須フィールドなし
            {"cover_letter": ""},  # 空の応募文
            {"cover_letter": "a" * 2001},  # 応募文が長すぎる
            {"cover_letter": "応募文", "resume_url": "invalid_url"}  # 無効なURL
        ]

        for application_data in test_cases:
            response = await client.post(
                f"/api/v1/jobs/{test_job.job_id}/apply",
                json=application_data,
                headers={"Authorization": f"Bearer {authenticated_user_token}"}
            )

            assert response.status_code == 422
            error_data = response.json()
            assert "detail" in error_data

    async def test_get_user_applications(self, client, authenticated_user_token, test_job, test_user, db):
        """ユーザーの応募履歴取得テスト"""
        # テスト用応募を作成
        applications = []
        for i in range(3):
            application = Application(
                application_id=i + 1,
                job_id=test_job.job_id,
                user_id=test_user.user_id,
                cover_letter=f"応募文{i + 1}",
                resume_url="https://example.com/resume.pdf",
                status=ApplicationStatus.APPLIED,
                applied_at=datetime.now() - timedelta(days=i),
                created_at=datetime.now() - timedelta(days=i),
                updated_at=datetime.now() - timedelta(days=i)
            )
            applications.append(application)
            db.add(application)
        db.commit()

        response = await client.get(
            "/api/v1/applications/me",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        assert data["total"] == 3

        # 応募日時の降順でソートされていることを確認
        for i in range(len(data["items"]) - 1):
            current = datetime.fromisoformat(data["items"][i]["applied_at"].replace("Z", "+00:00"))
            next_item = datetime.fromisoformat(data["items"][i + 1]["applied_at"].replace("Z", "+00:00"))
            assert current >= next_item

    async def test_get_application_detail(self, client, authenticated_user_token, test_job, test_user, db):
        """応募詳細取得テスト"""
        application = Application(
            application_id=1,
            job_id=test_job.job_id,
            user_id=test_user.user_id,
            cover_letter="応募文詳細",
            resume_url="https://example.com/resume.pdf",
            status=ApplicationStatus.APPLIED,
            applied_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(application)
        db.commit()

        response = await client.get(
            f"/api/v1/applications/{application.application_id}",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["application_id"] == application.application_id
        assert data["cover_letter"] == application.cover_letter
        assert data["status"] == ApplicationStatus.APPLIED.value
        assert "job" in data
        assert data["job"]["title"] == test_job.title

    async def test_get_application_detail_not_found(self, client, authenticated_user_token):
        """存在しない応募詳細取得テスト"""
        response = await client.get(
            "/api/v1/applications/99999",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 404
        error_data = response.json()
        assert error_data["detail"] == "Application not found"

    async def test_get_application_detail_unauthorized(self, client, authenticated_user_token, test_job, db):
        """他ユーザーの応募詳細取得テスト"""
        # 他のユーザーを作成
        other_user = User(
            user_id=2,
            email="other@example.com",
            hashed_password="hashed_password",
            age_range="20-24",
            gender="女性",
            is_active=True,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(other_user)

        application = Application(
            application_id=1,
            job_id=test_job.job_id,
            user_id=other_user.user_id,
            cover_letter="他ユーザーの応募",
            resume_url="https://example.com/resume.pdf",
            status=ApplicationStatus.APPLIED,
            applied_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(application)
        db.commit()

        response = await client.get(
            f"/api/v1/applications/{application.application_id}",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 403
        error_data = response.json()
        assert error_data["detail"] == "Access denied to this application"

    async def test_withdraw_application(self, client, authenticated_user_token, test_job, test_user, db):
        """応募取り下げテスト"""
        application = Application(
            application_id=1,
            job_id=test_job.job_id,
            user_id=test_user.user_id,
            cover_letter="取り下げ予定の応募",
            resume_url="https://example.com/resume.pdf",
            status=ApplicationStatus.APPLIED,
            applied_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(application)
        db.commit()

        response = await client.patch(
            f"/api/v1/applications/{application.application_id}/withdraw",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ApplicationStatus.WITHDRAWN.value
        assert data["message"] == "Application withdrawn successfully"

    async def test_withdraw_application_invalid_status(self, client, authenticated_user_token, test_job, test_user, db):
        """無効なステータスでの応募取り下げテスト"""
        application = Application(
            application_id=1,
            job_id=test_job.job_id,
            user_id=test_user.user_id,
            cover_letter="面接済みの応募",
            resume_url="https://example.com/resume.pdf",
            status=ApplicationStatus.INTERVIEW_SCHEDULED,
            applied_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(application)
        db.commit()

        response = await client.patch(
            f"/api/v1/applications/{application.application_id}/withdraw",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 400
        error_data = response.json()
        assert "Cannot withdraw application" in error_data["detail"]

    @patch("app.services.email_service.send_application_confirmation_email")
    async def test_apply_to_job_email_notification(self, mock_send_email, client, authenticated_user_token, test_job):
        """応募時のメール通知テスト"""
        mock_send_email.return_value = AsyncMock()

        application_data = {
            "cover_letter": "メール通知テスト用応募",
            "resume_url": "https://example.com/resume.pdf"
        }

        response = await client.post(
            f"/api/v1/jobs/{test_job.job_id}/apply",
            json=application_data,
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 201
        mock_send_email.assert_called_once()

    async def test_get_applications_with_filters(self, client, authenticated_user_token, test_job, test_user, db):
        """フィルター付き応募履歴取得テスト"""
        # 異なるステータスの応募を作成
        statuses = [ApplicationStatus.APPLIED, ApplicationStatus.INTERVIEW_SCHEDULED, ApplicationStatus.REJECTED]
        for i, status in enumerate(statuses):
            application = Application(
                application_id=i + 1,
                job_id=test_job.job_id,
                user_id=test_user.user_id,
                cover_letter=f"応募文{i + 1}",
                resume_url="https://example.com/resume.pdf",
                status=status,
                applied_at=datetime.now() - timedelta(days=i),
                created_at=datetime.now() - timedelta(days=i),
                updated_at=datetime.now() - timedelta(days=i)
            )
            db.add(application)
        db.commit()

        # ステータス別フィルタリング
        response = await client.get(
            "/api/v1/applications/me",
            params={"status": ApplicationStatus.APPLIED.value},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["status"] == ApplicationStatus.APPLIED.value

    async def test_application_analytics(self, client, authenticated_user_token, test_job, test_user, db):
        """応募分析データ取得テスト"""
        # 様々なステータスの応募を作成
        statuses = [
            ApplicationStatus.APPLIED,
            ApplicationStatus.INTERVIEW_SCHEDULED,
            ApplicationStatus.REJECTED,
            ApplicationStatus.HIRED
        ]

        for i, status in enumerate(statuses):
            application = Application(
                application_id=i + 1,
                job_id=test_job.job_id,
                user_id=test_user.user_id,
                cover_letter=f"応募文{i + 1}",
                resume_url="https://example.com/resume.pdf",
                status=status,
                applied_at=datetime.now() - timedelta(days=i * 7),
                created_at=datetime.now() - timedelta(days=i * 7),
                updated_at=datetime.now() - timedelta(days=i * 7)
            )
            db.add(application)
        db.commit()

        response = await client.get(
            "/api/v1/applications/me/analytics",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "total_applications" in data
        assert "status_breakdown" in data
        assert "monthly_applications" in data
        assert data["total_applications"] == 4

    async def test_application_rate_limit(self, client, authenticated_user_token, test_job):
        """応募レート制限テスト"""
        application_data = {
            "cover_letter": "レート制限テスト",
            "resume_url": "https://example.com/resume.pdf"
        }

        # 短時間で複数回応募を試行
        responses = []
        for i in range(5):
            response = await client.post(
                f"/api/v1/jobs/{test_job.job_id}/apply",
                json=application_data,
                headers={"Authorization": f"Bearer {authenticated_user_token}"}
            )
            responses.append(response)

        # 最初の応募は成功、残りは制限される
        assert responses[0].status_code == 201
        for response in responses[1:]:
            assert response.status_code in [400, 429]  # 既に応募済みまたはレート制限