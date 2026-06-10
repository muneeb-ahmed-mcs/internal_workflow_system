# Document Approval Workflow System (Django)

## Overview

A production-style **Django-based document approval workflow system** designed to simulate ERP-grade approval processes with sequential routing, role-based access control. The system demonstrates scalable workflow architecture similar to ERP platforms like Frappe/ERPNext.

---

## Key Capabilities

- Multi-stage **sequential approval engine**
- Role-based access control (Employee, Approver, Admin)
- PDF document upload and validation
- State-driven workflow transitions (Draft → Pending → Approved/Rejected)
- Strict enforcement of approval sequence logic
- Reporting with aging and current approver visibility
- Admin-managed user and workflow configuration

---

## Architecture Highlights

- Clean separation of **business logic and Django models**
- Workflow state transitions handled at backend service layer
- Sequence-based approval engine ensuring deterministic processing
- Extensible design for future integration with:
  - Microservices
  - External APIs
- Designed with ERP workflow patterns in mind

---

## Installation & Setup

### 1. Clone Repository
```bash
git clone <repo-url>
cd <project-folder>
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Migration
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create Admin User
```bash
python manage.py createsuperuser
```

### 6. Run Application
```bash
python manage.py runserver
```

---

## Default Credentials

Test credentials are provided in:

```
user_credentials.txt
```

Use these credentials for Employee and Approver roles during testing.

---

## Live Website to access

YOu can visit website to check all the features:

```
[Visit Web Portal](https://imperial-produce-duty.ngrok-free.dev)
```

Use these credentials for Employee and Approver roles during testing.

---

## System Configuration (Important)

### Step 1: Django Admin Setup
- Create Groups:
  - `Employee Group`
  - `Approver Group`

### Step 2: User Assignment
- Assign users to respective groups via Django Admin:
  - Employee users → Employee Group
  - Approver users → Approver Group

---

## Workflow Usage

### Employee Role
- Create Document Request
- Upload required PDF file
- Assign one or more approvers
- Define approval sequence order
- Submit for approval workflow initiation

### Approver Role
- Access assigned documents only
- Only the active sequence approver can take action
- Approve or Reject with comments
- System automatically advances workflow or terminates it

### Admin Role
- Manage users and groups
- Monitor all document workflows
- Control system-level configurations

---

## Business Rules & Validations

- PDF attachment is mandatory before submission
- Minimum one approver required
- Strict sequential approval enforcement
- Rejection at any stage terminates workflow
- Final approval requires all approvers to approve
- Only current approver can perform actions

---

## Design Principles

- Backend-first architecture (business logic enforced server-side)
- Workflow engine designed for extensibility
- ERP-inspired modular structure
- Scalable to multi-tenant workflow systems

---

## Assumptions

- Users are managed via Django Admin
- Approvers are pre-assigned before workflow submission
- Approval sequence is defined per request
- System is used in internal enterprise environment

---

## Future Enhancements

- Email / WhatsApp notification integration
- Workflow visual designer UI
- SLA tracking and escalation rules
- API-first architecture support
- Role-based dashboard analytics
- Multi-tenant organization support

---

# ❓ Part 4 — Clarification Questions

Before implementation, the following questions i will clarify with the business stakeholders:

1. Can a document request support **parallel approvals**, or must it always follow strict sequence order?
2. Is the requester allowed to act as an **approver in the same workflow**?
3. Should users be able to **edit a request after submission**, or should it be locked?
4. What should happen when an approver does not respond before the **due date** (escalation, reminders, or auto-overdue)?
5. Can approvers be **added or removed after submission**?
6. Do we require **versioning of uploaded PDFs** after rejection or resubmission?
7. Are **notifications (email/WhatsApp)** required in real-time or optional per department?
8. Is **delegation of approval** allowed (assigning approval responsibility to another user)?
9. Should audit logs be visible to employees, or restricted to admins only?
10. Do approval rules differ per department (i.e., **department-specific workflows**)?

---

# 📌 Assumptions

The following assumptions were made during implementation:

1. The workflow is strictly **sequential**, based on the `Sequence` field in the approver list.
2. Once a request is submitted, core fields (title, type, PDF, approvers) are **locked for editing**.
3. Only the **current pending approver** can approve or reject a request.
4. If any approver rejects, the request is immediately marked as **Rejected and workflow stops**.
5. A request is marked **Approved only when all approvers approve sequentially**.
6. PDF attachment is mandatory before submission.
7. The "Requested By" field is always the **authenticated user who created the request**.
8. The system is intended for **internal enterprise use only (single organization scope)**.
9. Notifications and reminders are considered **out of scope for this prototype**.
10. "Aging in Days" is calculated as:
   - Current Date − Request Creation Date
11. Approvers are modeled using a **child table structure (one-to-many relationship)**.
12. Audit trail is assumed to be handled via **database records and status history fields**.

---
# 🧠 Part 3 — ERP/Frappe Thinking

This section explains how the implemented Django prototype maps to an ERP/Frappe-style system design and workflow engine.

---

## 1. How would you map this into an ERP system?

This system directly maps to a typical ERP workflow module used in enterprise systems such as Purchase Orders, Expense Claims, or HR approvals.

### Mapping Overview:

- **DocumentRequest → ERP Transaction DocType**
  - Core business entity representing a workflow-enabled document.

- **Approver → Child Table (Line Items)**
  - Each record represents a single approval step in the workflow chain.

- **sequence field → Workflow order engine**
  - Defines strict sequential approval logic.

- **status field → Workflow State**
  - Draft → Pending Approval → Approved → Rejected

- **get_current_approver() → Workflow Resolver**
  - Determines the active user responsible for the next action.

- **save_formset() → Workflow Transition Handler**
  - Controls state transitions and enforces approval rules.

👉 This effectively replicates a **mini workflow engine inside Django ORM**, similar to ERPNext Workflow system.

---

## 2. Which parts should be configurable by admin users?

To align with ERP design principles, business rules should be configurable without code changes:

### Configurable Components:

- Request Types:
  - Internal Approval
  - Client Submission
  - Contract Review
  - Signature Request

- Approval Roles:
  - Reviewer
  - Approver
  - Signatory

- Department Master Data

- Workflow Rules:
  - Sequential vs parallel approval
  - Required number of approvers
  - Mandatory approval roles

- Status Flow Rules:
  - When request moves to Pending Approval
  - When request auto-completes

- File Rules:
  - Allowed file types (PDF only)
  - File size limits

- SLA / Due Date Rules:
  - Priority-based escalation logic

---

## 3. What permissions would you apply?

A Role-Based Access Control (RBAC) model is required.

### Roles:

#### 👤 Employee
- Create document requests
- View only own requests
- Cannot approve or modify submitted requests

#### 🧑 Approver Group
- Can only act on assigned pending approvals
- Can only update:
  - status
  - comments
  - action_date
- Cannot modify request details

#### 🔐 Superuser / Admin
- Full system access
- Can override workflow rules
- Can modify approvers and statuses

---

### Permission Rules Applied:

- Record-level restriction (`requested_by = user`)
- Workflow-based access (only current approver can act)
- Field-level locking using `readonly_fields`
- Queryset filtering based on user role

---

## 4. What validations should happen server-side?

All critical business rules must be enforced at backend level to ensure data integrity.

### Already Implemented Validations:

- At least one approver must be assigned
- Each approver must have a unique sequence number
- PDF attachment is mandatory before submission
- Only PDF file type is allowed
- Only current approver can take action
- Sequential approval enforcement
- Rejection immediately stops workflow
- Prevent unauthorized editing using readonly restrictions

---

### Recommended ERP-Grade Enhancements:

- Prevent duplicate approver users in same request
- Ensure sequence continuity (1 → 2 → 3)
- Enforce due_date >= created_at
- Prevent manual status override outside workflow engine
- Block out-of-order approval attempts (API + UI)

---

## 5. What audit trail would you keep?

A complete audit system is essential for enterprise compliance.

### Document Level Audit:

- Created by / created at
- Status changes (Draft → Pending → Approved/Rejected)
- PDF upload history
- Department and metadata changes

---

### Approver Level Audit:

- Approver user
- Action taken (Approve / Reject)
- Action timestamp
- Comments per approval step

---

### Workflow Event Logging:

| Event Type | Description |
|------------|------------|
| REQUEST_CREATED | Document request created |
| SUBMITTED_FOR_APPROVAL | Sent into workflow |
| APPROVER_ACTION | Approval or rejection action |
| WORKFLOW_COMPLETED | Final approval achieved |
| WORKFLOW_REJECTED | Workflow terminated |

---

### ERP Equivalent:

- Versioning system (history tracking)
- Activity Log / Comment Log
- Communication logs

---

## 6. If implemented in Frappe/ERPNext, what concepts would you use?

This system aligns closely with ERPNext architecture.

---

### 🧾 DocTypes
- Document Request (Parent DocType)
- Approver (Child Table DocType)

---

### 🔁 Workflow Engine
Instead of custom Django logic, ERPNext would use:
- Workflow Definition
- Workflow States
- Workflow Actions
- Role-based transitions

---

### 👥 Roles & Permissions
- Role Permission Manager
- User Permissions (Department-based filtering)
- Workflow Role Assignment

---

### 📊 Reports
- Pending Approval Report
- Document Status Report
- Aging Report
- Approver Performance Report

---

### ⚙️ Server Scripts
Used for backend automation:
- validate (pre-save validation)
- before_submit (workflow start)
- on_update (approval updates)

---

### 🖥️ Client Scripts
Used for UI behavior:
- Hide/show fields based on role
- Disable editing after submission
- Show Approve/Reject buttons dynamically

---

### 🔌 Hooks
Used for event-driven logic:
- send notifications
- enforce workflow rules
- trigger audit logs

---

### 🌐 APIs
- Create Document Request
- Fetch pending approvals
- Approve / Reject actions
- Workflow status tracking

---

## 🧩 Summary Insight

This implementation is essentially a **custom workflow engine built using Django Admin**, which mirrors ERPNext’s approval system design.

It demonstrates:

- Workflow state management
- Sequential approval logic
- Role-based access control
- Server-side validation enforcement

👉 In ERP/Frappe terms, this is a **lightweight approval engine built using core framework primitives instead of a full workflow module**.


## License

This project is developed as part of a technical assessment and prototype demonstration.

