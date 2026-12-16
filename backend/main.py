import os, hashlib, secrets, datetime as dt
from collections import defaultdict
from typing import Optional
import httpx, jwt
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

SECRET = os.getenv("JWT_SECRET", "change-me")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

engine = create_engine("sqlite:///expensewise.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()

# ---------- Models ----------
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"))

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    type = Column(String)  # income | expense
    amount = Column(Float)
    description = Column(String, default="")
    date = Column(Date)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    category = relationship("Category")

class Budget(Base):
    __tablename__ = "budgets"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    month = Column(String)  # YYYY-MM
    amount = Column(Float)

Base.metadata.create_all(engine)

# ---------- Schemas ----------
class Cred(BaseModel):
    email: str
    password: str

class CategoryIn(BaseModel):
    name: str

class TxIn(BaseModel):
    type: str
    amount: float
    description: str = ""
    date: dt.date
    category_id: Optional[int] = None

class BudgetIn(BaseModel):
    amount: float

# ---------- Auth ----------
def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()

def check_pw(pw, stored):
    return hash_pw(pw, stored.split("$")[0]) == stored

def make_token(uid):
    exp = dt.datetime.utcnow() + dt.timedelta(hours=12)
    return jwt.encode({"sub": str(uid), "exp": exp}, SECRET, algorithm="HS256")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")

def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)):
    try:
        uid = int(jwt.decode(token, SECRET, algorithms=["HS256"])["sub"])
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    user = db.get(User, uid)
    if not user:
        raise HTTPException(401, "User not found")
    return user

app = FastAPI(title="ExpenseWise API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/auth/register")
def register(c: Cred, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=c.email).first():
        raise HTTPException(400, "Email already registered")
    u = User(email=c.email, password_hash=hash_pw(c.password))
    db.add(u); db.commit()
    for n in ["Food", "Transport", "Rent", "Shopping", "Bills", "Salary", "Other"]:
        db.add(Category(name=n, user_id=u.id))
    db.commit()
    return {"access_token": make_token(u.id)}

@app.post("/auth/login")
def login(f: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = db.query(User).filter_by(email=f.username).first()
    if not u or not check_pw(f.password, u.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": make_token(u.id), "token_type": "bearer"}

# ---------- Categories ----------
@app.get("/categories")
def list_cats(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name} for c in db.query(Category).filter_by(user_id=u.id)]

@app.post("/categories")
def add_cat(c: CategoryIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    cat = Category(name=c.name, user_id=u.id); db.add(cat); db.commit()
    return {"id": cat.id, "name": cat.name}

@app.put("/categories/{cid}")
def edit_cat(cid: int, c: CategoryIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    cat = db.query(Category).filter_by(id=cid, user_id=u.id).first()
    if not cat: raise HTTPException(404, "Not found")
    cat.name = c.name; db.commit()
    return {"id": cat.id, "name": cat.name}

@app.delete("/categories/{cid}")
def del_cat(cid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    cat = db.query(Category).filter_by(id=cid, user_id=u.id).first()
    if not cat: raise HTTPException(404, "Not found")
    db.query(Transaction).filter_by(category_id=cid).update({"category_id": None})
    db.delete(cat); db.commit()
    return {"ok": True}

# ---------- Transactions ----------
def tx_out(t):
    return {"id": t.id, "type": t.type, "amount": t.amount, "description": t.description,
            "date": t.date.isoformat(), "category_id": t.category_id,
            "category": t.category.name if t.category else "Uncategorized"}

def month_range(m):
    y, mo = map(int, m.split("-"))
    start = dt.date(y, mo, 1)
    end = dt.date(y + (mo == 12), mo % 12 + 1, 1)
    return start, end

def month_txs(db, uid, m):
    s, e = month_range(m)
    return db.query(Transaction).filter(Transaction.user_id == uid, Transaction.date >= s, Transaction.date < e).order_by(Transaction.date.desc()).all()

@app.get("/transactions")
def list_tx(month: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [tx_out(t) for t in month_txs(db, u.id, month)]

@app.post("/transactions")
def add_tx(t: TxIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if t.type not in ("income", "expense") or t.amount <= 0:
        raise HTTPException(400, "Invalid type or amount")
    row = Transaction(user_id=u.id, **t.model_dump()); db.add(row); db.commit(); db.refresh(row)
    return tx_out(row)

@app.put("/transactions/{tid}")
def edit_tx(tid: int, t: TxIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Transaction).filter_by(id=tid, user_id=u.id).first()
    if not row: raise HTTPException(404, "Not found")
    for k, v in t.model_dump().items(): setattr(row, k, v)
    db.commit(); db.refresh(row)
    return tx_out(row)

@app.delete("/transactions/{tid}")
def del_tx(tid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Transaction).filter_by(id=tid, user_id=u.id).first()
    if not row: raise HTTPException(404, "Not found")
    db.delete(row); db.commit()
    return {"ok": True}

# ---------- Budget ----------
@app.get("/budget/{month}")
def get_budget(month: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    b = db.query(Budget).filter_by(user_id=u.id, month=month).first()
    return {"month": month, "amount": b.amount if b else 0}

@app.put("/budget/{month}")
def set_budget(month: str, b: BudgetIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Budget).filter_by(user_id=u.id, month=month).first()
    if row: row.amount = b.amount
    else: db.add(Budget(user_id=u.id, month=month, amount=b.amount))
    db.commit()
    return {"month": month, "amount": b.amount}

# ---------- Dashboard ----------
def totals(txs):
    inc = sum(t.amount for t in txs if t.type == "income")
    exp = sum(t.amount for t in txs if t.type == "expense")
    return inc, exp

@app.get("/dashboard/{month}")
def dashboard(month: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    txs = month_txs(db, u.id, month)
    inc, exp = totals(txs)
    by_cat = defaultdict(float)
    for t in txs:
        if t.type == "expense":
            by_cat[t.category.name if t.category else "Uncategorized"] += t.amount
    y, mo = map(int, month.split("-"))
    trend = []
    for i in range(5, -1, -1):
        yy, mm = y, mo - i
        while mm < 1: mm += 12; yy -= 1
        key = f"{yy}-{mm:02d}"
        i2, e2 = totals(month_txs(db, u.id, key))
        trend.append({"month": key, "income": i2, "expense": e2})
    b = db.query(Budget).filter_by(user_id=u.id, month=month).first()
    return {"income": inc, "expense": exp, "balance": inc - exp, "budget": b.amount if b else 0,
            "by_category": [{"name": k, "value": round(v, 2)} for k, v in by_cat.items()], "trend": trend}

# ---------- AI insights (Gemini) ----------
def fallback_summary(d):
    top = max(d["by_category"], key=lambda x: x["value"], default=None)
    lines = [f"Income {d['income']:.2f}, expenses {d['expense']:.2f}, balance {d['balance']:.2f}."]
    if top: lines.append(f"Your biggest spending category is {top['name']} ({top['value']:.2f}).")
    if d["budget"]:
        pct = d["expense"] / d["budget"] * 100
        lines.append(f"You have used {pct:.0f}% of your monthly budget.")
    lines.append("(Set GEMINI_API_KEY to get AI-generated insights.)")
    return " ".join(lines)

@app.post("/ai/insights/{month}")
async def insights(month: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    d = dashboard(month, u, db)
    if not GEMINI_KEY:
        return {"insights": fallback_summary(d), "source": "fallback"}
    recent = [f"{t.date} {t.type} {t.amount} {t.category.name if t.category else '-'} {t.description}"
              for t in month_txs(db, u.id, month)[:60]]
    prompt = ("You are a personal finance coach. Analyse this month's data and reply with: "
              "1) a short summary, 2) spending patterns, 3) three concrete tips to save money. "
              "Be concise, use plain text bullets.\n"
              f"Month: {month}\nIncome: {d['income']}\nExpenses: {d['expense']}\nBudget: {d['budget']}\n"
              f"By category: {d['by_category']}\nPrevious months: {d['trend']}\nTransactions:\n" + "\n".join(recent))
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(url, params={"key": GEMINI_KEY}, json={"contents": [{"parts": [{"text": prompt}]}]})
            r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        return {"insights": text, "source": "gemini"}
    except Exception as ex:
        return {"insights": fallback_summary(d) + f" (Gemini error: {ex})", "source": "fallback"}
