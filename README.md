# GitHub App PR Automation 🚀

A Python-based GitHub App integration that automates the complete Pull Request lifecycle using the GitHub REST API.

## ✨ Features

* 🔐 GitHub App authentication using JWT
* 🔁 Installation access token generation
* 🌿 Branch creation from default branch
* 📄 File creation/update via API
* 🔀 Pull Request creation
* 📋 List open Pull Requests
* ✅ Auto-merge Pull Requests
* ⚡ Fully async implementation using httpx

---

## 🏗️ Architecture

```
GitHub App (JWT)
        ↓
Installation Token
        ↓
GitHub REST API
        ↓
Repo Automation (Branch → Commit → PR → Merge)
```

---

## 🧠 How It Works

1. Generate JWT using GitHub App private key
2. Exchange JWT for Installation Access Token
3. Perform API operations:

   * Create branch
   * Push file
   * Create PR
   * Merge PR

---

## 📂 Project Structure

```
.
├── script.py
├── .env
├── .gitignore
└── README.md
```

---

## ⚙️ Configuration

Update the following variables:

```python
APP_ID = "your_app_id"
INSTALLATION_ID = "your_installation_id"
PRIVATE_KEY_PATH = "./your-private-key.pem"

TARGET_OWNER = "repo_owner"
TARGET_REPO = "repo_name"
```

---

## ▶️ Usage

### 1. Install dependencies

```bash 
  create and activate virtual environment according to your OS
```

```bash
pip install PyJWT cryptography httpx    
```

### 2. Run the script

```bash
python script.py
```

---

## 🔄 PR Automation Flow

* Create feature branch
* Push file to new branch
* Create Pull Request
* List open PRs
* Merge PR automatically

---

## 🔐 Permissions Required

Your GitHub App must have:

* `Contents: Read & Write`
* `Pull Requests: Read & Write`

---

## ⚠️ Security Notes

* Never commit your `.pem` private key
* Use environment variables for secrets
* Installation tokens are short-lived (~1 hour)
* Always follow least-privilege principle

---

## 🚀 Example Output

```
Branch 'feature-api-update-v1' created successfully
Successfully pushed! Commit SHA: xxxx
Created PR #1
Successfully merged PR #1
```

---

## 📌 Use Cases

* CI/CD automation
* Repo maintenance bots
* Auto documentation updates
* Multi-tenant GitHub integrations

---

## 🛠️ Tech Stack

* Python (Asyncio)
* httpx (Async HTTP client)
* PyJWT (JWT authentication)
* GitHub REST API

---

## 👨‍💻 Author

Mohd Asim

---

## 📜 License

MIT License
