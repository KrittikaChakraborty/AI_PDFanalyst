from pydantic import BaseModel
from typing import List

class Queryrequest(BaseModel):
    query: str
    selected_pdfs: List[str]
    
class UserCreate(BaseModel):
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str
