"""
main.py
API: POST /memberships
Luồng: SELECT xác thực customer_id -> SELECT xác thực card_number trùng
       -> INSERT an toàn -> trả về cấu trúc JSON 6 trường chuẩn.
"""
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import CustomerModel, MembershipModel
from schemas import MembershipCreate, MembershipData, StandardResponse

# Tạo bảng nếu chưa tồn tại (dùng cho môi trường dev/demo)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Membership Card API")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Bắt MỌI HTTPException được raise trong toàn bộ API và ép về
    đúng cấu trúc JSON 6 trường, để Client không bao giờ nhận
    format lỗi mặc định rời rạc của FastAPI.
    """
    detail = exc.detail if isinstance(exc.detail, dict) else {"message": str(exc.detail)}
    body = StandardResponse(
        success=False,
        status_code=exc.status_code,
        message=detail.get("message", "Đã xảy ra lỗi"),
        error_code=detail.get("error_code"),
        data=None,
    )
    return JSONResponse(status_code=exc.status_code, content=body.model_dump())


@app.post("/memberships", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def create_membership(payload: MembershipCreate, db: Session = Depends(get_db)):
    # Bước 1: SELECT xác thực khách hàng có tồn tại không
    # (bắt buộc kiểm tra TRƯỚC khi insert để tránh ForeignKeyViolationError)
    customer = db.query(CustomerModel).filter(
        CustomerModel.id == payload.customer_id
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": "Khách hàng không tồn tại trên hệ thống",
                "error_code": "CUSTOMER_NOT_FOUND",
            },
        )

    # Bước 2: SELECT xác thực card_number chưa bị người khác sử dụng
    existing_card = db.query(MembershipModel).filter(
        MembershipModel.card_number == payload.card_number
    ).first()

    if existing_card is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Mã số thẻ thành viên này đã được sử dụng",
                "error_code": "CARD_NUMBER_DUPLICATED",
            },
        )

    # Bước 3: Cả hai điều kiện đều pass -> an toàn để INSERT
    new_membership = MembershipModel(
        card_number=payload.card_number,
        customer_id=payload.customer_id,
    )

    try:
        db.add(new_membership)
        db.commit()
        db.refresh(new_membership)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": "Không thể tạo thẻ thành viên, vui lòng thử lại",
                "error_code": "INTERNAL_SERVER_ERROR",
            },
        )

    return StandardResponse(
        success=True,
        status_code=status.HTTP_201_CREATED,
        message="Tạo thẻ thành viên thành công",
        error_code=None,
        data=MembershipData.model_validate(new_membership).model_dump(),
    )
