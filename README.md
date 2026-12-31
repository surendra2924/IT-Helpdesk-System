# IT Helpdesk & Incident Management System

A web-based IT Helpdesk application developed as a hands-on portfolio project to demonstrate incident management, ticket lifecycle management, role-based access control, SLA monitoring, and self-service IT support.

## Project Overview

The application allows employees to submit IT support requests, track their ticket status, and access troubleshooting guides.

IT administrators can manage support tickets, update incident statuses, document troubleshooting actions, and monitor resolution deadlines.

## Key Features

### Employee Features

- Account registration and authentication
- Personal support dashboard
- Create and track support tickets
- Search and filter tickets
- View troubleshooting and resolution notes
- Monitor ticket SLA status
- Access the IT troubleshooting knowledge base

### Administrator Features

- Administrator dashboard
- View and manage all support tickets
- Update ticket status
- Record troubleshooting and resolution notes
- View ticket activity history
- Monitor SLA deadlines and overdue tickets

### Additional Features

- Role-Based Access Control (RBAC)
- Secure password hashing
- CSRF protection
- Server-side input validation
- SQLite database persistence
- Priority-based SLA tracking
- Responsive dashboard interface
- Searchable knowledge base with 8 articles
- Automated unit and integration testing

## Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.11 | Application development |
| Flask | Backend web framework |
| SQLite | Database management |
| HTML5 | Web page structure |
| CSS3 | Responsive user interface |
| Jinja2 | Dynamic HTML templates |
| Werkzeug | Password hashing |
| unittest | Automated testing |
| Git and GitHub | Version control |

## Application Workflow

```mermaid
flowchart TD
    A[Employee Login] --> B[Create Support Ticket]
    B --> C[Ticket Status: Open]
    C --> D[Administrator Reviews Ticket]
    D --> E[In Progress]
    E --> F[Record Troubleshooting Notes]
    F --> G[Resolve Ticket]
    G --> H[Record Resolution Notes]
    H --> I[Employee Views Resolution]
```

## SLA Management

The application uses configurable demonstration targets based on ticket priority.

| Priority | Resolution Target |
|---|---|
| High | 4 hours |
| Medium | 8 hours |
| Low | 24 hours |

SLA status is calculated using ticket creation and resolution timestamps.

Supported SLA statuses:

- On Track
- Overdue
- SLA Met
- SLA Breached
- Not Tracked

An active ticket is marked overdue when its resolution deadline has passed. A resolved ticket is evaluated against its recorded resolution time.

These are sample SLA targets for this portfolio project, not universal industry standards. Targets use calendar hours in UTC. Reopened tickets retain their original deadline.

## Knowledge Base

The application provides eight sample IT troubleshooting guides:

1. Wi-Fi Not Connecting
2. VPN Connection Failed
3. DNS Resolution Issue
4. Printer Not Working
5. Outlook Not Opening
6. Computer Running Slowly
7. Unable to Login
8. Password Reset Request

Users can search articles and filter them by category.

## Project Architecture

```mermaid
flowchart LR
    A[Employee / Administrator] --> B[HTML and CSS Interface]
    B --> C[Flask Application]
    C --> D[Authentication and Access Control]
    C --> E[Ticket Management]
    C --> F[SLA Tracking]
    C --> G[Knowledge Base]
    E --> H[SQLite Database]
    D --> H
    F --> H
```

## Project Structure

```text
IT-Helpdesk-System/
├── app.py
├── ticket_history.py
├── sla.py
├── knowledge_base.py
├── requirements.txt
├── README.md
├── .gitignore
├── static/
│   └── style.css
├── templates/
│   ├── base.html
│   ├── auth.html
│   ├── index.html
│   ├── ticket.html
│   └── knowledge.html
└── tests/
    ├── test_app.py
    └── test_sla.py
```

The SQLite database is created locally when the application is initialized. Databases, backups, virtual environments, and secret files are excluded from version control.

## Installation and Setup

### Prerequisites

- Python 3.11
- Git (if cloning the repository)
- A web browser

### 1. Download the Project

Clone this repository or download and extract its ZIP archive.

Open a terminal inside the project folder.

### 2. Create a Virtual Environment

```bash
python3.11 -m venv .venv
```

Activate the environment on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows PowerShell, create the environment using:

```powershell
py -3.11 -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure the Secret Key

On macOS or Linux:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

On Windows PowerShell:

```powershell
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```

The secret key is stored in the terminal environment and must not be committed to GitHub.

Set it again when starting a new terminal session.

### 5. Create an Administrator Account

```bash
python -m flask --app app create-admin
```

Enter a username and password when prompted.

Administrator accounts are created through the command line. Public registration creates employee accounts only.

### 6. Run the Application

```bash
python app.py
```

Open the following URL in a web browser:

```text
http://127.0.0.1:5001
```

Use the administrator account or register a new employee account to explore the application.

## Automated Testing

The project includes 17 automated tests.

| Test Suite | Tests | Verified Result |
|---|---:|---|
| SLA Unit Tests | 8 | Passed |
| Application Integration Tests | 9 | Passed |
| Total | 17 | 17 Passed |

Testing covers:

- Login and logout
- Employee registration
- Password hashing
- Authentication requirements
- Role-based access control
- CSRF protection
- Input validation
- Ticket lifecycle management
- Resolution note validation
- Database persistence
- Knowledge Base search and filtering
- SLA deadlines and overdue detection

Run all automated tests using:

```bash
python -m unittest discover -s tests -v
```

Verified test execution on December 30, 2026:

```text
Ran 17 tests in 1.840s

OK
```

Application tests use a temporary database to avoid modifying personal or existing ticket data.

## Security and Project Scope

The application includes password hashing, session-based authentication, server-side access control, CSRF protection and input validation.

This is a locally tested educational portfolio application, not a production-ready enterprise helpdesk platform.

Public deployment would require additional security hardening, HTTPS configuration, rate limiting, operational monitoring and a production application server.

## Future Enhancements

- Knowledge Base troubleshooting assistant
- Email notifications
- Ticket assignment to support technicians
- Attachment support
- SLA reporting and analytics

## Author

Surendra Babu Akula

B.Tech Information Technology

GitHub: [surendra2924](https://github.com/surendra2924)

## Application Screenshots

### 1. Administrator Dashboard

![Administrator Dashboard](screenshots/admin-dashboard.png)

### 2. Employee Dashboard

![Employee Dashboard](screenshots/employee-dashboard.png)

### 3. Ticket Details and SLA Tracking

![Ticket Details](screenshots/ticket-details.png)

### 4. Knowledge Base

![Knowledge Base](screenshots/knowledge-base.png)

### 5. Login Page

![Login Page](screenshots/login.png)