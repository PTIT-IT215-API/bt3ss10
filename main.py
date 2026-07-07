from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base

# 1. Cấu hình cơ sở dữ liệu
# Thay đổi chuỗi kết nối này để phù hợp với thông tin MySQL của bạn
# Ví dụ: mysql+pymysql://user:password@localhost:3306/your_database_name
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:root@localhost:3306/inventory_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 2. Định nghĩa SQLAlchemy Model
class InventoryModel(Base):
    __tablename__ = "inventories"
    id = Column(Integer, primary_key=True, index=True)
    warehouse_code = Column(String(50), unique=True, nullable=False, index=True)
    location = Column(String(100), nullable=False)

# Tạo bảng trong cơ sở dữ liệu nếu chưa tồn tại
# (Chỉ chạy một lần khi khởi động ứng dụng hoặc khi cần tạo schema)
Base.metadata.create_all(bind=engine)

# 3. Định nghĩa Pydantic Model cho đầu vào API
class InventoryCreate(BaseModel):
    warehouse_code: str
    location: str

# Định nghĩa Pydantic Model cho đầu ra API (tùy chọn, nhưng nên có để hiển thị dữ liệu trả về)
class InventoryResponse(BaseModel):
    id: int
    warehouse_code: str
    location: str

    class Config:
        orm_mode = True # Cho phép Pydantic đọc dữ liệu từ SQLAlchemy model

# 4. Dependency để lấy Session cơ sở dữ liệu
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 5. Khởi tạo ứng dụng FastAPI
app = FastAPI()

# 6. API Endpoint: POST /inventories
@app.post("/inventories", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
def create_inventory(
    inventory: InventoryCreate, 
    db: Session = Depends(get_db)
):
    # Bước 1: Kiểm tra xem mã kho vận đã tồn tại chưa
    existing_inventory = db.query(InventoryModel).filter(InventoryModel.warehouse_code == inventory.warehouse_code).first()
    
    if existing_inventory:
        # Nếu đã tồn tại, chặn đứng và trả về lỗi 400 Bad Request
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã kho vận đã tồn tại trên hệ thống, không thể tạo trùng"
        )

    # Bước 2: Nếu chưa tồn tại, tạo bản ghi mới
    new_inventory = InventoryModel(
        warehouse_code=inventory.warehouse_code,
        location=inventory.location
    )
    db.add(new_inventory)
    db.commit()
    db.refresh(new_inventory) # Làm mới đối tượng để có ID do DB tạo
    
    return new_inventory
