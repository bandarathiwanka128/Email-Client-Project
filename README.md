# Email Client Project

A fully functional desktop email client built with Python and Tkinter. Supports sending emails via SMTP and reading emails via IMAP with a modern dark-themed UI.

---

## Screenshots

> **Inbox View**
> ![Inbox View](docs/screenshots/inbox.png)

> **Compose Email**
> ![Compose View](docs/screenshots/compose.png)

> **Email Detail View**
> ![Email Detail](docs/screenshots/email_detail.png)

---

## Features

- **Send Emails (SMTP)**
  - TLS-encrypted connection to Gmail SMTP (port 587)
  - Attach multiple files (PDF, images, documents, etc.)
  - Success/failure notifications after sending

- **Receive Emails (IMAP)**
  - SSL-encrypted connection to Gmail IMAP (port 993)
  - Fetches latest 20 inbox messages
  - Shows sender, subject, date, and body preview
  - Click any email to open the full view

- **Attachment Support**
  - Browse and attach multiple files when composing
  - Detect attachments in received emails with file icons
  - One-click download to a local folder

- **Modern Dark UI**
  - Dark theme inspired by Catppuccin Mocha
  - Left sidebar navigation (Inbox / Compose / Sent / Settings)
  - Responsive layout with scrollable lists
  - Status bar showing connection info

---

## Technologies Used

| Component     | Technology              |
|---------------|-------------------------|
| Language      | Python 3.8+             |
| GUI           | tkinter (built-in)      |
| Email sending | smtplib (built-in)      |
| Email reading | imaplib (built-in)      |
| Email parsing | email (built-in)        |
| Env loading   | python-dotenv           |

---

## Network Protocols

### SMTP (Simple Mail Transfer Protocol)
- Used to **send** emails
- Connects to `smtp.gmail.com:587`
- Uses **STARTTLS** to upgrade to TLS encryption
- Commands: `EHLO`, `STARTTLS`, `AUTH LOGIN`, `MAIL FROM`, `RCPT TO`, `DATA`, `QUIT`

### IMAP (Internet Message Access Protocol)
- Used to **read** emails from the server
- Connects to `imap.gmail.com:993`
- Uses **SSL/TLS** from the start of the connection
- Commands: `LOGIN`, `SELECT`, `FETCH`, `LOGOUT`

### TLS (Transport Layer Security)
- Encrypts all email traffic to prevent interception
- SMTP uses STARTTLS (upgrade inside existing connection)
- IMAP uses implicit TLS (encrypted from connection start)

---

## Setup Instructions

### 1. Prerequisites
- Python 3.8 or higher: https://python.org
- A Gmail account with **2-Step Verification** enabled
- A Gmail **App Password** (16-character, not your regular password)

### 2. Clone the Repository
```bash
git clone https://github.com/bandarathiwanka128/Email-Client-Project.git
cd Email-Client-Project
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Create the .env File
Create a file named `.env` in the project root:
```
EMAIL_ADDRESS=your.email@gmail.com
EMAIL_PASSWORD=xxxx xxxx xxxx xxxx
APP_NAME=Email Project
```
> **Never commit .env to Git!** It is already listed in `.gitignore`.

### 5. Run the Application
```bash
python main.py
```

---

## Project Structure

```
Email-Client-Project/
├── main.py                  # Entry point
├── smtp_client.py           # Send email logic (SMTP)
├── imap_client.py           # Receive email logic (IMAP)
├── email_parser.py          # Parse RFC 822 email messages
├── attachment_handler.py    # Save/download attachments
├── config.py                # Load .env and app configuration
├── ui/
│   ├── __init__.py
│   ├── app.py               # Main application window
│   ├── inbox_view.py        # Inbox email list view
│   ├── compose_view.py      # Compose email form
│   ├── email_view.py        # Single email detail view
│   └── sidebar.py           # Navigation sidebar
├── .env                     # Credentials (gitignored)
├── .gitignore
├── requirements.txt
├── README.md
└── docs/
    └── wireshark_analysis.md  # SMTP/IMAP Wireshark analysis guide
```

---

## How to Get a Gmail App Password

1. Go to your Google Account: https://myaccount.google.com
2. Navigate to **Security** → **2-Step Verification** (enable if not already)
3. Scroll down to **App passwords**
4. Select app: **Mail**, device: **Windows Computer** (or any)
5. Click **Generate** — copy the 16-character password
6. Paste it in your `.env` as `EMAIL_PASSWORD`

---

## Security Notes

- The `.env` file is **excluded from git** via `.gitignore`
- All network traffic is **encrypted** using TLS/SSL
- App passwords are safer than regular passwords for scripts (limited access)
- Never share your `.env` file or commit it to any public repository

---

## Author

**Bandarathiwanka**
- GitHub: [@bandarathiwanka128](https://github.com/bandarathiwanka128)
- Email: bandarathiwanka128@gmail.com
# Email-Client-Project
