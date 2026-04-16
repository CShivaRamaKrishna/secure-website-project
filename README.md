# Access Control Mechanisms for Secure Websites

This project is a practical implementation of the concepts presented in the research paper "Access Control Mechanisms for Secure Websites". It demonstrates a multi-layered security system in a simple web application using Python and Flask.

## Features

1. **Multi-Factor Authentication (MFA) at Login:** Users must provide a username, password, and a Time-based One-Time Password (TOTP) from an authenticator app.
2. **Hierarchical Access Control:** The application has two levels of access:
   * **General Area:** Accessible immediately after a successful login.
   * **Sensitive Area:** Requires a secondary authentication step—a 4-digit PIN—even after the user is logged in.
3. **Secure Storage:** Passwords and PINs are securely hashed and are not stored in plain text.

## Project Structure

- `app.py`: The main Flask application file containing all routes and logic.
- `database.py`: Defines the `User` model and database configuration.
- `templates/`: Contains all HTML templates for the user interface.
- `static/`: Contains the CSS stylesheet.
- `app.db`: The SQLite database file (will be created on first run).

## Setup and Installation

1. **Clone the repository or download the files.**
2. **Create and activate a virtual environment:**

   ```bash
   python -m venv venv
   # On Windows: venv\Scripts\activate
   # On macOS/Linux: source venv/bin/activate
   ```
3. **Install the required dependencies:**

   ```bash
   pip install Flask Flask-SQLAlchemy Flask-Login pyotp qrcode[pil] Werkzeug
   ```
4. **Get an Authenticator App:**
   You will need an authenticator app on your smartphone to use this project.

   - Google Authenticator (iOS/Android)
   - Authy (iOS/Android)
   - Microsoft Authenticator (iOS/Android)

## How to Run the Application

1. Make sure you are in the project directory (`secure-website-project/`) with your virtual environment activated.
2. Run the Flask application:

   ```bash
   python app.py
   ```
3. Open your web browser and navigate to `http://127.0.0.1:5001`.

## How to Use

1. **Register:**

   - Click on "Register".
   - Fill in a username, password, and a 4-digit PIN.
   - You will be redirected to the "2FA Setup" page.
2. **Set Up 2FA:**

   - Open your authenticator app on your phone.
   - Scan the QR code displayed on the screen. This will add a new account to your app.
   - Click the "Go to Login" button.
3. **Login (Layer 1):**

   - Enter your username and password.
   - Open your authenticator app and enter the 6-digit code it shows for "SecureWebApp".
   - Click "Login". You will be taken to the dashboard.
4. **Access Sensitive Data (Layer 2):**

   - From the dashboard, click the "Sensitive Data" link or button.
   - You will be prompted to enter your 4-digit PIN.
   - Enter the correct PIN to view the sensitive information. If you enter the wrong PIN, you will be denied access.
5. **Logout:**

   - Clicking "Logout" will end your session and require you to log in again. It also clears your PIN verification status.
