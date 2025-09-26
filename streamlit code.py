Python 3.13.5 (v3.13.5:6cb20a219a8, Jun 11 2025, 12:23:45) [Clang 16.0.0 (clang-1600.0.26.6)] on darwin
Enter "help" below or click "Help" above for more information.
import streamlit as st
import hashlib
import time
import uuid
from dataclasses import dataclass, asdict
from typing import List, Dict

# ------------------------
# Blockchain Models
# ------------------------

def sha256(s: str) -> str:
    return hashlib.sha256(s.encode('utf-8')).hexdigest()

@dataclass
class Transaction:
    sender: str
    recipient: str
    amount: float
    timestamp: float
    txid: str = None

    def __post_init__(self):
        if not self.txid:
            self.txid = sha256(f"{self.sender}{self.recipient}{self.amount}{self.timestamp}{uuid.uuid4()}")

    def to_dict(self):
        return {"sender": self.sender, "recipient": self.recipient, "amount": self.amount,
                "timestamp": self.timestamp, "txid": self.txid}

@dataclass
class Block:
    index: int
    timestamp: float
    transactions: List[Transaction]
    previous_hash: str
    nonce: int = 0
    hash: str = None

    def compute_hash(self):
        block_string = str(self.index) + str(self.timestamp) + str([t.to_dict() for t in self.transactions]) + self.previous_hash + str(self.nonce)
        return sha256(block_string)

# ------------------------
# Blockchain Implementation
# ------------------------

class SimpleBlockchain:
    def __init__(self, difficulty=2):
        self.chain: List[Block] = []
        self.pending_transactions: List[Transaction] = []
        self.difficulty = difficulty
        self.create_genesis_block()

    def create_genesis_block(self):
        if self.chain:
            return
        genesis = Block(index=0, timestamp=time.time(), transactions=[], previous_hash='0')
        genesis.hash = genesis.compute_hash()
        self.chain.append(genesis)

    @property
    def last_block(self) -> Block:
        return self.chain[-1]

    def add_transaction(self, transaction: Transaction):
        self.pending_transactions.append(transaction)

    def proof_of_work(self, block: Block):
        block.nonce = 0
        computed_hash = block.compute_hash()
        target = '0' * self.difficulty
        while not computed_hash.startswith(target):
            block.nonce += 1
            computed_hash = block.compute_hash()
        return computed_hash

    def mine_pending_transactions(self):
        if not self.pending_transactions:
            return None
        new_block = Block(
            index=self.last_block.index + 1,
            timestamp=time.time(),
            transactions=list(self.pending_transactions),
            previous_hash=self.last_block.hash
        )
        new_block.hash = self.proof_of_work(new_block)
        self.chain.append(new_block)
        self.pending_transactions = []
        return new_block

    def compute_balances(self) -> Dict[str, float]:
        balances: Dict[str, float] = {}
        for block in self.chain:
            for t in block.transactions:
                balances.setdefault(t.sender, 0)
                balances.setdefault(t.recipient, 0)
                if t.sender != "TEACHER":
                    balances[t.sender] -= t.amount
                balances[t.recipient] += t.amount
        for t in self.pending_transactions:
            balances.setdefault(t.sender, 0)
            balances.setdefault(t.recipient, 0)
            if t.sender != "TEACHER":
                balances[t.sender] -= t.amount
            balances[t.recipient] += t.amount
        return {k: v for k, v in balances.items() if abs(v) > 1e-9}

# ------------------------
# Streamlit App
# ------------------------

st.set_page_config(page_title="Classroom Crypto Coin", layout="wide")
st.title("📚 Classroom Crypto Coin System")

# Initialize session state
if 'blockchain' not in st.session_state:
    st.session_state.blockchain = SimpleBlockchain(difficulty=2)
if 'students' not in st.session_state:
    st.session_state.students = ['alice', 'bob', 'charlie', 'diana']

bc: SimpleBlockchain = st.session_state.blockchain

# Layout
col1, col2 = st.columns([2,3])

with col1:
    role = st.selectbox("I am a:", ["Teacher", "Student"])

    if role == "Teacher":
        st.subheader("Teacher Panel")
        award_to = st.selectbox("Award 1 coin to student:", st.session_state.students)
        if st.button("Give Coin"):
            tx = Transaction(sender="TEACHER", recipient=award_to, amount=1, timestamp=time.time())
            bc.add_transaction(tx)
            mined = bc.mine_pending_transactions()
            if mined:
                st.success(f"Awarded 1 coin to {award_to} in block {mined.index}.")

    else:
        st.subheader("Student Panel")
        student = st.selectbox("Select your username", st.session_state.students)
        recipient = st.selectbox("Send coins to:", [s for s in st.session_state.students if s != student])
        amount = st.number_input("Amount", min_value=0.0, format="%f")
        if st.button("Transfer Coins"):
            balances = bc.compute_balances()
            if amount <= 0:
                st.error("Amount must be positive.")
            elif amount > balances.get(student, 0):
                st.error(f"Insufficient balance. Your balance: {balances.get(student,0)}")
            else:
                tx = Transaction(sender=student, recipient=recipient, amount=float(amount), timestamp=time.time())
...                 bc.add_transaction(tx)
...                 st.success("Transfer created and will be confirmed after mining.")
... 
... with col2:
...     st.subheader("Balances & Leaderboard")
...     balances = bc.compute_balances()
...     leaderboard = sorted(balances.items(), key=lambda x: x[1], reverse=True)
...     if leaderboard:
...         for name, bal in leaderboard:
...             st.write(f"**{name}**: {bal:.2f} coins")
...     else:
...         st.info("No balances yet. Teacher can award coins to start.")
... 
...     st.markdown("---")
...     st.subheader("Pending Transactions")
...     if bc.pending_transactions:
...         for tx in bc.pending_transactions:
...             st.write(f"{tx.sender} → {tx.recipient} : {tx.amount}")
...     else:
...         st.write("No pending transactions.")
... 
...     st.markdown("---")
...     st.subheader("Recent Blocks")
...     for block in reversed(bc.chain[-5:]):
...         with st.expander(f"Block {block.index} | Hash: {block.hash[:10]}"):
...             st.write(f"Previous hash: {block.previous_hash}")
...             st.write(f"Nonce: {block.nonce}")
...             st.write("Transactions:")
...             if block.transactions:
...                 for t in block.transactions:
...                     st.write(f"- {t.sender} → {t.recipient} : {t.amount}")
...             else:
...                 st.write("No transactions")
... 
... st.sidebar.title("Controls")
... if st.sidebar.button("Reset Demo"):
...     st.session_state.clear()
...     st.experimental_rerun()
