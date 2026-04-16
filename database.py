# secure-website-project/database.py

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
# NEW: Import encryption utilities
from sqlalchemy import LargeBinary
from cryptography.fernet import Fernet
import os

# Generate a key for encryption. In a real app, load this from a secure config/env variable.
# For this project, we'll generate it once if it doesn't exist.
key_file = 'secret.key'
if not os.path.exists(key_file):
    key = Fernet.generate_key()
    with open(key_file, 'wb') as f:
        f.write(key)
with open(key_file, 'rb') as f:
    key = f.read()

cipher_suite = Fernet(key)

# Initialize SQLAlchemy
db = SQLAlchemy()

# User model for the database
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    pin_hash = db.Column(db.String(256), nullable=False)
    otp_secret = db.Column(db.String(16), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    
    logs = db.relationship('ActivityLog', backref='user', lazy=True)
    # NEW: Relationship to sensitive data
    sensitive_data = db.relationship('SensitiveData', backref='user', uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def set_pin(self, pin):
        self.pin_hash = generate_password_hash(pin)

    def check_pin(self, pin):
        return check_password_hash(self.pin_hash, pin)

# ActivityLog model (no changes here)
class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    activity_type = db.Column(db.String(100), nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)

# --- NEW: SensitiveData Model with Encryption ---
class SensitiveData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True)
    
    # Store encrypted data for the new fields
    _account_number = db.Column('account_number', LargeBinary)
    _ifsc_code = db.Column('ifsc_code', LargeBinary)
    _atm_pin = db.Column('atm_pin', LargeBinary)
    
    # Helper properties for account_number
    @property
    def account_number(self):
        return cipher_suite.decrypt(self._account_number).decode() if self._account_number else ""

    @account_number.setter
    def account_number(self, value):
        self._account_number = cipher_suite.encrypt(value.encode()) if value and value.strip() else None

    # Helper properties for ifsc_code
    @property
    def ifsc_code(self):
        return cipher_suite.decrypt(self._ifsc_code).decode() if self._ifsc_code else ""

    @ifsc_code.setter
    def ifsc_code(self, value):
        self._ifsc_code = cipher_suite.encrypt(value.encode()) if value and value.strip() else None

    # Helper properties for atm_pin
    @property
    def atm_pin(self):
        return cipher_suite.decrypt(self._atm_pin).decode() if self._atm_pin else ""

    @atm_pin.setter
    def atm_pin(self, value):
        self._atm_pin = cipher_suite.encrypt(value.encode()) if value and value.strip() else None