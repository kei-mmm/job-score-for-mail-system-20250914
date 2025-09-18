"""
求人管理API エンドポイント
求人データのCRUD操作、スコア管理、検索機能
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, date

from app.core.database import get_db
from app.services.scoring.functional_basic_score import calculate_basic_scores
from app.services.scoring.functional_seo_score import calculate_seo_scores
from app.models.job import Jobs
from app.schemas.job import (
    JobResponse, JobCreate, JobUpdate, JobSearchParams,
    JobScoreResponse, JobScoreUpdate, JobListResponse
)

router = APIRouter()


@router.get("/", response_model=JobListResponse)
async def get_jobs(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(20, ge=1, le=100, description="取得件数上限"),
    search: Optional[str] = Query(None, description="検索キーワード"),
    pref_cd: Optional[int] = Query(None, ge=1, le=47, description="都道府県コード"),
    employment_type_cd: Optional[int] = Query(None, description="雇用形態コード"),
    min_fee: Optional[int] = Query(None, ge=0, description="最低手数料"),
    order_by: str = Query("reg_date", description="ソート項目"),
    order_direction: str = Query("desc", regex="^(asc|desc)$", description="ソート方向"),
    db: Session = Depends(get_db)
):
    """
    求人一覧取得

    - **skip**: ページネーション用スキップ件数
    - **limit**: 1ページあたりの件数 (最大100件)
    - **search**: 求人名・企業名・内容での検索
    - **pref_cd**: 都道府県コードフィルター
    - **employment_type_cd**: 雇用形態フィルター
    - **min_fee**: 最低手数料フィルター
    - **order_by**: ソート項目 (reg_date, fee, job_id)
    - **order_direction**: ソート方向 (asc/desc)
    """

    query = db.query(Jobs).filter(Jobs.del_flg == False)

    # フィルター適用
    if search:
        query = query.filter(
            (Jobs.application_name.contains(search)) |
            (Jobs.company_name.contains(search)) |
            (Jobs.job_contents.contains(search))
        )

    if pref_cd:
        query = query.filter(Jobs.pref_cd == pref_cd)

    if employment_type_cd:
        query = query.filter(Jobs.employment_type_cd == employment_type_cd)

    if min_fee:
        query = query.filter(Jobs.fee >= min_fee)

    # ソート
    if order_by == "reg_date":
        order_column = Jobs.reg_date
    elif order_by == "fee":
        order_column = Jobs.fee
    elif order_by == "job_id":
        order_column = Jobs.job_id
    else:
        order_column = Jobs.reg_date

    if order_direction == "asc":
        query = query.order_by(order_column.asc())
    else:
        query = query.order_by(order_column.desc())

    # 件数取得
    total = query.count()

    # ページネーション
    jobs = query.offset(skip).limit(limit).all()

    return JobListResponse(
        jobs=[JobResponse.from_orm(job) for job in jobs],
        total=total,
        skip=skip,
        limit=limit,
        has_more=(skip + limit) < total
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    db: Session = Depends(get_db)
):
    """
    求人詳細取得

    指定された求人IDの詳細情報を取得
    """
    job = db.query(Jobs).filter(
        Jobs.job_id == job_id,
        Jobs.del_flg == False
    ).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"求人ID {job_id} が見つかりません"
        )

    return JobResponse.from_orm(job)


@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    job_data: JobCreate,
    db: Session = Depends(get_db)
):
    """
    求人作成

    新規求人データを作成
    """
    # 求人データ作成
    job = Jobs(
        **job_data.dict(),
        reg_date=datetime.now(),
        mod_date=datetime.now(),
        del_flg=False,
        disp_flg=True
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return JobResponse.from_orm(job)


@router.put("/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: int,
    job_data: JobUpdate,
    db: Session = Depends(get_db)
):
    """
    求人更新

    既存求人データを更新
    """
    job = db.query(Jobs).filter(
        Jobs.job_id == job_id,
        Jobs.del_flg == False
    ).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"求人ID {job_id} が見つかりません"
        )

    # フィールド更新
    update_data = job_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(job, field, value)

    job.mod_date = datetime.now()

    db.commit()
    db.refresh(job)

    return JobResponse.from_orm(job)


@router.delete("/{job_id}")
async def delete_job(
    job_id: int,
    db: Session = Depends(get_db)
):
    """
    求人削除（論理削除）

    求人データを論理削除（del_flg=True）
    """
    job = db.query(Jobs).filter(
        Jobs.job_id == job_id,
        Jobs.del_flg == False
    ).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"求人ID {job_id} が見つかりません"
        )

    job.del_flg = True
    job.mod_date = datetime.now()

    db.commit()

    return {"message": f"求人ID {job_id} を削除しました"}


@router.post("/{job_id}/calculate-scores", response_model=JobScoreResponse)
async def calculate_job_scores(
    job_id: int,
    db: Session = Depends(get_db)
):
    """
    求人スコア計算

    指定された求人の基礎スコア・SEOスコアを計算
    """
    job = db.query(Jobs).filter(
        Jobs.job_id == job_id,
        Jobs.del_flg == False
    ).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"求人ID {job_id} が見つかりません"
        )

    # スコア計算
    basic_scores = calculate_basic_scores(db, [job_id])
    seo_scores = calculate_seo_scores(db, [job_id])

    basic_score = basic_scores.get(job_id, 0.0)
    seo_score = seo_scores.get(job_id, 0.0)

    return JobScoreResponse(
        job_id=job_id,
        basic_score=basic_score,
        seo_score=seo_score,
        calculated_at=datetime.now()
    )


@router.post("/batch-calculate-scores")
async def batch_calculate_scores(
    job_ids: List[int],
    db: Session = Depends(get_db)
):
    """
    求人スコア一括計算

    複数求人のスコアを一括計算
    """
    if len(job_ids) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="一度に計算できる求人は100件までです"
        )

    # 求人存在確認
    existing_jobs = db.query(Jobs).filter(
        Jobs.job_id.in_(job_ids),
        Jobs.del_flg == False
    ).all()

    existing_job_ids = [job.job_id for job in existing_jobs]
    missing_ids = set(job_ids) - set(existing_job_ids)

    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"以下の求人IDが見つかりません: {list(missing_ids)}"
        )

    # スコア計算
    basic_scores = calculate_basic_scores(db, existing_job_ids)
    seo_scores = calculate_seo_scores(db, existing_job_ids)

    # 結果作成
    results = []
    for job_id in existing_job_ids:
        results.append(JobScoreResponse(
            job_id=job_id,
            basic_score=basic_scores.get(job_id, 0.0),
            seo_score=seo_scores.get(job_id, 0.0),
            calculated_at=datetime.now()
        ))

    return {
        "results": results,
        "processed_count": len(results),
        "requested_count": len(job_ids)
    }


@router.get("/search/advanced", response_model=JobListResponse)
async def advanced_search(
    params: JobSearchParams = Depends(),
    db: Session = Depends(get_db)
):
    """
    高度な求人検索

    複合条件での求人検索
    """
    query = db.query(Jobs).filter(Jobs.del_flg == False)

    # 検索条件適用
    if params.keyword:
        query = query.filter(
            (Jobs.application_name.contains(params.keyword)) |
            (Jobs.company_name.contains(params.keyword)) |
            (Jobs.job_contents.contains(params.keyword))
        )

    if params.pref_codes:
        query = query.filter(Jobs.pref_cd.in_(params.pref_codes))

    if params.employment_types:
        query = query.filter(Jobs.employment_type_cd.in_(params.employment_types))

    if params.min_salary:
        query = query.filter(Jobs.min_salary >= params.min_salary)

    if params.max_salary:
        query = query.filter(Jobs.max_salary <= params.max_salary)

    if params.min_fee:
        query = query.filter(Jobs.fee >= params.min_fee)

    if params.max_fee:
        query = query.filter(Jobs.fee <= params.max_fee)

    if params.start_date:
        query = query.filter(Jobs.reg_date >= params.start_date)

    if params.end_date:
        query = query.filter(Jobs.reg_date <= params.end_date)

    # ソート
    if params.sort_by == "fee":
        order_column = Jobs.fee
    elif params.sort_by == "salary":
        order_column = Jobs.min_salary
    elif params.sort_by == "reg_date":
        order_column = Jobs.reg_date
    else:
        order_column = Jobs.job_id

    if params.sort_order == "asc":
        query = query.order_by(order_column.asc())
    else:
        query = query.order_by(order_column.desc())

    # ページネーション
    total = query.count()
    jobs = query.offset(params.skip).limit(params.limit).all()

    return JobListResponse(
        jobs=[JobResponse.from_orm(job) for job in jobs],
        total=total,
        skip=params.skip,
        limit=params.limit,
        has_more=(params.skip + params.limit) < total
    )


@router.get("/statistics/summary")
async def get_job_statistics(
    db: Session = Depends(get_db)
):
    """
    求人統計情報取得

    求人データの基本統計情報
    """
    from sqlalchemy import func

    # 基本統計
    total_jobs = db.query(Jobs).filter(Jobs.del_flg == False).count()
    active_jobs = db.query(Jobs).filter(
        Jobs.del_flg == False,
        Jobs.disp_flg == True
    ).count()

    # 雇用形態別統計
    employment_stats = db.query(
        Jobs.employment_type_cd,
        func.count(Jobs.job_id).label('count')
    ).filter(Jobs.del_flg == False).group_by(Jobs.employment_type_cd).all()

    # 都道府県別統計（上位10）
    pref_stats = db.query(
        Jobs.pref_cd,
        func.count(Jobs.job_id).label('count')
    ).filter(Jobs.del_flg == False).group_by(Jobs.pref_cd).order_by(
        func.count(Jobs.job_id).desc()
    ).limit(10).all()

    # 手数料統計
    fee_stats = db.query(
        func.avg(Jobs.fee).label('avg_fee'),
        func.min(Jobs.fee).label('min_fee'),
        func.max(Jobs.fee).label('max_fee'),
        func.count(Jobs.job_id).label('fee_job_count')
    ).filter(
        Jobs.del_flg == False,
        Jobs.fee.is_not(None)
    ).first()

    return {
        "basic_stats": {
            "total_jobs": total_jobs,
            "active_jobs": active_jobs,
            "inactive_jobs": total_jobs - active_jobs
        },
        "employment_type_stats": [
            {"employment_type_cd": stat[0], "count": stat[1]}
            for stat in employment_stats
        ],
        "prefecture_stats": [
            {"pref_cd": stat[0], "count": stat[1]}
            for stat in pref_stats
        ],
        "fee_stats": {
            "avg_fee": float(fee_stats.avg_fee) if fee_stats.avg_fee else 0,
            "min_fee": fee_stats.min_fee or 0,
            "max_fee": fee_stats.max_fee or 0,
            "job_count": fee_stats.fee_job_count or 0
        },
        "generated_at": datetime.now()
    }