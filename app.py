# secure-website-project/app.py

import os
import io
import base64
import pyotp
import qrcode
from datetime import datetime # Add this import
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from database import db, User, ActivityLog, SensitiveData 

# --- App Configuration ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'a-very-secret-key-that-you-should-change'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Database and Login Manager Initialization ---
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    # Use the recommended db.session.get() instead of User.query.get()
    return db.session.get(User, int(user_id))

# --- Helper function for logging ---
def log_activity(user_id, activity_type, ip_address):
    log = ActivityLog(user_id=user_id, activity_type=activity_type, ip_address=ip_address)
    db.session.add(log)
    db.session.commit()

# --- Application Routes ---

# Registration Route (No changes needed here)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        pin = request.form['pin']

        if User.query.filter_by(username=username).first():
            flash('Username already exists. Please choose another.', 'danger')
            return redirect(url_for('register'))

        new_user = User(username=username)
        new_user.set_password(password)
        new_user.set_pin(pin)
        new_user.otp_secret = pyotp.random_base32()

        db.session.add(new_user)
        db.session.commit()
        
        session['new_user_id'] = new_user.id
        
        flash('Registration successful! Please set up your OTP.', 'success')
        return redirect(url_for('setup_otp'))
    return render_template('register.html')


# OTP Setup Route (No changes needed here)
@app.route('/setup-otp')
def setup_otp():
    if 'new_user_id' not in session:
        return redirect(url_for('login'))
        
    user = User.query.get(session['new_user_id'])
    if not user:
        return redirect(url_for('login'))

    totp = pyotp.TOTP(user.otp_secret)
    provisioning_uri = totp.provisioning_uri(name=user.username, issuer_name="SecureWebApp")

    img = qrcode.make(provisioning_uri)
    buf = io.BytesIO()
    img.save(buf)
    buf.seek(0)
    img_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    
    session.pop('new_user_id', None)

    return render_template('setup_otp.html', qr_code=img_b64)

# Login Route (MODIFIED to add logging)
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        otp_token = request.form['otp_token']
        
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            totp = pyotp.TOTP(user.otp_secret)
            if totp.verify(otp_token):
                login_user(user)
                
                # --- NEW: Update last login and log activity ---
                user.last_login = datetime.utcnow()
                log_activity(user.id, "Successful Login", request.remote_addr)
                # --- End new code ---
                
                flash('Login successful!', 'success')
                return redirect(url_for('index'))
            else:
                # --- NEW: Log failed login attempt ---
                log_activity(user.id, "Failed Login (Invalid OTP)", request.remote_addr)
                # --- End new code ---
                flash('Invalid OTP token.', 'danger')
        else:
            if user:
                # --- NEW: Log failed login attempt ---
                log_activity(user.id, "Failed Login (Invalid Password)", request.remote_addr)
                # --- End new code ---
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

# Logout Route (No changes needed here)
@app.route('/logout')
@login_required
def logout():
    session.pop('pin_verified', None)
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# Dashboard/Index Route (MODIFIED to fetch data)
@app.route('/')
@login_required
def index():
    # --- NEW: Fetch recent activity logs ---
    activity_logs = ActivityLog.query.filter_by(user_id=current_user.id).order_by(ActivityLog.timestamp.desc()).limit(5).all()
    # --- End new code ---
    return render_template('index.html', logs=activity_logs)

# PIN Entry Route (MODIFIED to add logging)
@app.route('/enter-pin', methods=['GET', 'POST'])
@login_required
def enter_pin():
    if request.method == 'POST':
        pin = request.form['pin']
        if current_user.check_pin(pin):
            session['pin_verified'] = True
            # --- NEW: Log PIN verification ---
            log_activity(current_user.id, "PIN Verification Success", request.remote_addr)
            # --- End new code ---
            flash('PIN verification successful!', 'success')
            return redirect(url_for('sensitive_area'))
        else:
            # --- NEW: Log failed PIN verification ---
            log_activity(current_user.id, "PIN Verification Failed", request.remote_addr)
            # --- End new code ---
            flash('Invalid PIN.', 'danger')
    return render_template('enter_pin.html')

# Sensitive Data Route (MODIFIED for individual field updates)
@app.route('/sensitive', methods=['GET', 'POST'])
@login_required
def sensitive_area():
    if not session.get('pin_verified'):
        flash('Please verify your PIN to access this area.', 'warning')
        return redirect(url_for('enter_pin'))
    
    # Fetch or create the sensitive data record for the user
    user_data = current_user.sensitive_data
    if not user_data:
        user_data = SensitiveData(user_id=current_user.id)
        db.session.add(user_data)
        db.session.commit()

    if request.method == 'POST':
        # Identify which field is being updated
        field_to_update = request.form.get('field')
        value = request.form.get('value')

        if field_to_update == 'account_number':
            user_data.account_number = value
        elif field_to_update == 'ifsc_code':
            user_data.ifsc_code = value
        elif field_to_update == 'atm_pin':
            user_data.atm_pin = value
        
        db.session.commit()
        log_activity(current_user.id, f"Updated Sensitive Data ({field_to_update})", request.remote_addr)
        flash(f'Your {field_to_update.replace("_", " ")} has been securely updated!', 'success')
        
        # Redirect to the same page to prevent form resubmission issues
        return redirect(url_for('sensitive_area'))
    
    return render_template('sensitive.html', data=user_data)

# --- Main Execution ---
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5001)