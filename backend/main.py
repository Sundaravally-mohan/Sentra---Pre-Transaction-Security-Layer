import io
import time
import base64
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel
from sklearn.ensemble import IsolationForest
import os
from dotenv import load_dotenv
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_FALLBACK_LINK = "https://buy.stripe.com/test_fZu3cv3xf4UR92lf9XaAw02"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
# ==========================================================
# DIRECT CONFIGURATION (No .env file needed for prototype)
# ==========================================================


# Initialize Supabase
supabase = None
try:
    from supabase import create_client
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception:
    supabase = None

# Initialize Stripe
stripe_mod = None
try:
    import stripe as stripe_mod
    stripe_mod.api_key = STRIPE_SECRET_KEY
except Exception:
    stripe_mod = None

# Initialize OpenAI (ChatGPT API)
openai_client = None
try:
    from openai import OpenAI
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
except Exception:
    openai_client = None

app = FastAPI(title="Sentra AI Engine")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Train IsolationForest baseline
X_normal = np.array([
    [450, 900, 1, 0], [1200, 1100, 1, 0], [850, 800, 1, 0],
    [2500, 1500, 2, 0], [300, 750, 1, 0], [1800, 1200, 1, 0], [620, 950, 1, 0],
])
model = IsolationForest(contamination=0.15, random_state=42)
model.fit(X_normal)

# In-memory queue for stealth external-phone attack alerts
pending_attacks = []

class TransactionRequest(BaseModel):
    recipient: str
    amount: float
    paste_speed_ms: int = 900
    hop_count: int = 1
    is_proxy_ip: int = 0
    upi: str = ""
    id: str = ""
    sig_match: str = "97% (Matched)"
    utr: str = ""

class ChatRequest(BaseModel):
    message: str
    context: str = ""

class CheckoutRequest(BaseModel):
    recipient: str
    amount: float
    upi: str = ""

@app.get("/")
def health():
    return {
        "status": "Sentra AI Engine Online",
        "supabase_connected": supabase is not None,
        "stripe_connected": stripe_mod is not None,
        "openai_connected": openai_client is not None,
        "visual_engine": "Matplotlib 3D Ready"
    }

# ==========================================================
# 1. DYNAMIC STRIPE CHECKOUT (PRE-FILLS EXACT AMOUNT!)
# ==========================================================
def build_stripe_url(recipient: str, amount: float, upi: str = ""):
    if stripe_mod:
        try:
            session = stripe_mod.checkout.Session.create(
                mode="payment",
                line_items=[{
                    "price_data": {
                        "currency": "inr",
                        "product_data": {"name": f"NovaPay Transfer to {recipient} ({upi or 'UPI'})"},
                        "unit_amount": int(max(amount, 50) * 100),  # ₹ in paise (Stripe min ₹50)
                    },
                    "quantity": 1,
                }],
                success_url="https://example.com/?novapay_status=success",
                cancel_url="https://example.com/?novapay_status=cancel",
            )
            return session.url
        except Exception:
            pass
    return STRIPE_FALLBACK_LINK

@app.post("/create-checkout")
def create_checkout(req: CheckoutRequest):
    return {"url": build_stripe_url(req.recipient, req.amount, req.upi)}

@app.get("/pay")
def qr_direct_pay(name: str = "Payee", upi: str = "", amount: float = 500):
    """When scanned by a phone QR camera, immediately redirects to Stripe Checkout pre-filled with exact amount!"""
    return RedirectResponse(url=build_stripe_url(name, amount, upi))

# ==========================================================
# 2. STEALTH EXTERNAL-PHONE ATTACK TRIGGER
# ==========================================================
@app.get("/trigger-attack", response_class=HTMLResponse)
def trigger_attack(recipient: str = "Unknown Mule #99", amount: float = 18500):
    atk = {
        "id": f"ATK-{int(time.time()) % 9000 + 1000}",
        "recipient": recipient,
        "upi": "mule99@fastpay",
        "amount": amount,
        "risk": 96,
        "status": "blocked",
        "sigMatch": "14% (Bot Spoof)",
        "utr": f"UTR-STEALTH-{int(time.time()) % 999999}",
        "ts": time.time(),
    }
    pending_attacks.append(atk)
    return """
    <html><body style="background:#05080f;color:#10b981;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;text-align:center;">
      <div><h1>⚡ Signal Sent</h1><p style="color:#94a3b8;">Check the Sentra Company Console screen.</p></div>
    </body></html>
    """

@app.get("/poll-attack")
def poll_attack():
    if pending_attacks:
        return {"attack": pending_attacks.pop(0)}
    return {"attack": None}

# ==========================================================
# 3. OPENAI (CHATGPT) AI ASSISTANT
# ==========================================================
@app.post("/chat")
def chat_assistant(req: ChatRequest):
    if openai_client:
        try:
            resp = openai_client.chat.completions.create(
                model="gpt-6-luna",
                messages=[
                    {
                        "role": "developer",
                        "content": (
                            "You are Nova AI, the concise fintech and fraud-defense assistant "
                            "inside NovaPay x Sentra (a silent UPI/card fraud-defense platform "
                            "using IsolationForest ML). Answer clearly in 2-3 sentences."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Live context: {req.context}\nQuestion: {req.message}",
                    },
                ],
            )
            return {"reply": resp.choices[0].message.content, "engine": "gpt-6-luna"}
        except Exception as e:
            print("OPENAI ERROR:", e)

    return {
        "reply": f"Could not reach OpenAI right now. Check your terminal for the exact error. (Live context: {req.context})",
        "engine": "error",
    }

# ==========================================================
# 4. ML SCORING + SUPABASE SAVE
# ==========================================================
@app.post("/score")
def score_transaction(tx: TransactionRequest):
    features = np.array([[tx.amount, tx.paste_speed_ms, tx.hop_count, tx.is_proxy_ip]])
    prediction = model.predict(features)[0]
    raw_score = model.decision_function(features)[0]
    risk_score = int(np.clip((0.2 - raw_score) * 200, 5, 98))
    if tx.paste_speed_ms < 150 or tx.hop_count >= 3 or tx.is_proxy_ip == 1:
        risk_score = max(risk_score, 88)
    is_flagged = prediction == -1 or risk_score >= 65
    status = "blocked" if risk_score >= 82 else ("paused" if is_flagged else "completed")

    saved_to_db = False
    if supabase and tx.id:
        try:
            supabase.table("transactions").insert({
                "id": tx.id, "recipient": tx.recipient, "upi": tx.upi,
                "amount": tx.amount, "risk": risk_score, "status": status,
                "sig_match": tx.sig_match, "utr": tx.utr
            }).execute()
            saved_to_db = True
        except Exception:
            pass

    return {"recipient": tx.recipient, "risk_score": risk_score, "status": status, "saved_to_supabase": saved_to_db}

# ==========================================================
# 5. MATPLOTLIB 3D VISUALIZATIONS
# ==========================================================
@app.get("/heatmap3d")
def heatmap_3d_spending(period: str = "day"):
    fig = plt.figure(figsize=(6.8, 3.8), dpi=130, facecolor="#090f1f")
    ax = fig.add_subplot(111, projection="3d", facecolor="#090f1f")
    if period == "month":
        cols = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        cats = ["Food", "Travel", "Bills", "Friends", "Shop"]
        matrix = np.array([[5200,6100,5800,7200,6900,8400],[3100,4800,2900,5400,6200,7900],[4500,4500,4700,4600,4900,5100],[3800,5200,4100,6300,7100,8900],[4200,6700,5300,8100,9400,11200]])
        title = "3D Monthly Spending Heatmap"
    else:
        cols = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        cats = ["Food", "Travel", "Bills", "Friends", "Shop"]
        matrix = np.array([[480,620,540,710,1280,1650,1420],[320,290,410,380,950,1820,1100],[1200,0,0,850,0,0,450],[850,400,1200,600,2100,2450,1500],[350,920,480,1100,1750,2890,1340]])
        title = "3D Daily Spending Heatmap"
    _x, _y = np.arange(len(cols)), np.arange(len(cats))
    _xx, _yy = np.meshgrid(_x, _y)
    x, y, dz = _xx.ravel(), _yy.ravel(), matrix.ravel()
    cmap = matplotlib.colormaps["cool"]
    colors = [cmap(0.15 + 0.78 * (v / (dz.max() or 1))) for v in dz]
    ax.bar3d(x, y, np.zeros_like(x, dtype=float), 0.68, 0.62, dz, color=colors, shade=True, alpha=0.92)
    ax.set_xticks(_x + 0.34); ax.set_xticklabels(cols, color="#cbd5e1", fontsize=7.5, fontweight="bold")
    ax.set_yticks(_y + 0.31); ax.set_yticklabels(cats, color="#cbd5e1", fontsize=7.5, fontweight="bold")
    ax.tick_params(axis="z", colors="#94a3b8", labelsize=6.5)
    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = False; pane.set_edgecolor("#1e293b")
    ax.grid(color="#1e293b", linestyle=":", linewidth=0.5)
    ax.view_init(elev=26, azim=-48)
    ax.set_title(title, color="#f8fafc", fontsize=10, fontweight="bold", pad=8)
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format="png", facecolor="#090f1f"); plt.close(fig)
    return {"image": f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"}

@app.get("/plot3d")
def plot_3d_network(tx_id: str = "TX-1001", risk: int = 15, amount: float = 629):
    fig = plt.figure(figsize=(6.4, 3.6), dpi=120, facecolor="#090f1f")
    ax = fig.add_subplot(111, projection="3d", facecolor="#090f1f")
    xs = np.array([0, 1.5, 1.8, 3.2, 4.6])
    ys = np.array([0, 1.2, -1.1, 0.4 if risk < 65 else 1.8, 0.0])
    zs = np.array([0.4, 1.1, -0.3, 0.9 if risk < 65 else -1.2, 0.5])
    labels = ["User Device", "Bot/Paste" if risk >= 65 else "Rhythm OK", "Sig Match", "Mule Relay" if risk >= 80 else "NPCI Rail", "Sentra AI"]
    colors = ["#60a5fa", "#fbbf24" if risk >= 65 else "#34d399", "#818cf8", "#f87171" if risk >= 80 else "#38bdf8", "#10b981"]
    for a, b in [(0,1),(0,2),(1,3),(2,3),(3,4)]:
        ax.plot([xs[a],xs[b]], [ys[a],ys[b]], [zs[a],zs[b]], color="#475569", linewidth=1.8, alpha=0.8)
    ax.scatter(xs, ys, zs, c=colors, s=160, depthshade=True, edgecolors="#ffffff", linewidths=0.8)
    for i, label in enumerate(labels):
        ax.text(xs[i], ys[i], zs[i] + 0.35, label, color="#e2e8f0", fontsize=7.5, ha="center", weight="bold")
    ax.set_title(f"3D Forensic Graph — {tx_id} | ₹{amount:,.0f} (Risk {risk}/100)", color="#f8fafc", fontsize=9.5, fontweight="bold", pad=10)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = False; pane.set_edgecolor("#1e293b")
    ax.grid(color="#1e293b", linestyle=":", linewidth=0.5)
    ax.view_init(elev=22, azim=-42)
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format="png", facecolor="#090f1f"); plt.close(fig)
    return {"image": f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"}