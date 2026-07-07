from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class CustomerModel(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    memberships = relationship("MembershipModel", back_populates="customer")


class MembershipModel(Base):
    __tablename__ = "memberships"

    id = Column(Integer, primary_key=True, index=True)
    card_number = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)

    customer = relationship("CustomerModel", back_populates="memberships")
