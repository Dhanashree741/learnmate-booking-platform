# LearnMate — LSA Service Booking API

**Candidate:** Dhanashree Shinde  
**Position:** Python Backend Developer  
**Email:** shindedhanshree1210@gmail.com

A backend service for managing Learning Support Assistant (LSA) discovery, booking requests, and mock payment processing.

The project is built using Django REST Framework and PostgreSQL, with a focus on clean REST API design, relational database modeling, validation, transaction handling, query optimization, automated testing, and CI/CD.

## Project Overview

LearnMate allows parents to:

- Search for active Learning Support Assistants based on their skills.
- View relevant LSA profile information.
- Create booking requests for a selected LSA.
- Prevent overlapping bookings for the same LSA.
- Process a mock payment after a booking is created.
- Handle payment success and failure through a webhook.

The project also includes automated tests and a GitHub Actions workflow that runs the test suite whenever changes are pushed to the repository.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Web Framework | Django |
| API Framework | Django REST Framework |
| Database | PostgreSQL |
| ORM | Django ORM |
| External Integration | Mock Payment Service |
| HTTP Client | Requests |
| Testing | Django Test Framework |
| CI/CD | GitHub Actions |
| Configuration | python-decouple |

## Features

### LSA Search

Search active LSAs by skill using:

```text
GET /api/v1/lsas/search/?skill=<skill>
```

The search uses `prefetch_related()` to retrieve related skills efficiently and avoid unnecessary N+1 database queries.

### Booking Creation

Create a booking using:

```text
POST /api/v1/bookings/
```

The booking flow validates:

- Parent existence
- LSA existence
- Start and end times
- Valid booking duration
- LSA availability
- Overlapping bookings

### Payment Processing

A mock payment service is called after a booking is created.

The payment result determines whether the booking remains pending or is cancelled.

### Payment Webhook

The payment webhook simulates asynchronous payment updates:

```text
POST /api/v1/payments/webhook/
```

It updates both the payment and associated booking status.

### Transaction Safety

Booking and payment creation are handled using database transactions so related records are not left in an inconsistent state if payment processing fails.

---

# API Endpoints

## 1. Search LSAs

**GET**

```text
/api/v1/lsas/search/?skill=<skill>
```

Searches for active Learning Support Assistants who have the requested skill.

### Query Parameter

| Parameter | Required | Description |
|---|---|---|
| `skill` | Yes | Skill name to search for |

### Example

```text
GET /api/v1/lsas/search/?skill=ADHD%20Support
```

### Response

```json
[
    {
        "id": "lsa-uuid",
        "name": "Rohan Mehta",
        "email": "rohan@example.com",
        "bio": "Learning Support Assistant specializing in ADHD and mathematics support.",
        "hourly_rate": "900.00",
        "is_active": true,
        "skills": [
            "ADHD Support",
            "Mathematics Support"
        ]
    }
]
```

---

## 2. Create Booking

**POST**

```text
/api/v1/bookings/
```

Creates a booking request for a selected Learning Support Assistant.

### Request Body

```json
{
    "parent_id": "parent-uuid",
    "lsa_id": "lsa-uuid",
    "start_time": "2026-08-15T10:00:00Z",
    "end_time": "2026-08-15T11:00:00Z"
}
```

### Successful Response

**HTTP 201 Created**

```json
{
    "booking_id": "booking-uuid",
    "payment_id": "payment-uuid",
    "payment_reference": "mock_booking-uuid",
    "amount": "900.00",
    "booking_status": "PENDING_PAYMENT",
    "payment_status": "PENDING"
}
```

### Booking Validation

The API validates:

- Parent existence
- LSA existence
- Start and end times
- Valid booking duration
- LSA availability
- Overlapping bookings

If the LSA is already booked during the requested period:

**HTTP 400 Bad Request**

```json
{
    "booking": [
        "This LSA is already booked during the requested time."
    ]
}
```

---

## 3. Payment Webhook

**POST**

```text
/api/v1/payments/webhook/
```

Simulates a payment provider webhook and updates the payment and associated booking status.

### Request Body

```json
{
    "payment_reference": "mock_booking-uuid",
    "status": "SUCCESS"
}
```

### Supported Payment Statuses

- `SUCCESS`
- `FAILED`

### Successful Payment

```json
{
    "message": "Payment webhook processed successfully.",
    "payment_reference": "mock_booking-uuid",
    "payment_status": "SUCCESS",
    "booking_id": "booking-uuid",
    "booking_status": "CONFIRMED"
}
```

### Failed Payment

```json
{
    "message": "Payment webhook processed successfully.",
    "payment_reference": "mock_booking-uuid",
    "payment_status": "FAILED",
    "booking_id": "booking-uuid",
    "booking_status": "CANCELLED"
}
```

---

# Booking and Payment Flow

The booking lifecycle follows this flow:

```text
Parent
   |
   | Select LSA + time
   v
POST /api/v1/bookings/
   |
   | Validate request
   | Check availability
   | Prevent overlap
   v
Create Booking
   |
   | status = PENDING_PAYMENT
   v
Create Payment
   |
   | Mock payment service
   v
Payment Webhook
   |
   +----------------------+
   |                      |
 SUCCESS                FAILED
   |                      |
   v                      v
CONFIRMED              CANCELLED
```

Database operations involved in booking and payment creation are wrapped in a transaction to maintain data consistency.

---

# API Demonstration

### LSA Search

<img width="2452" height="1435" alt="LSA Search Output" src="https://github.com/user-attachments/assets/b0f5dec9-0596-426e-b1c1-0a513bafed00" />

### Booking Creation

<img width="602" height="338" alt="image" src="https://github.com/user-attachments/assets/a18dba38-b88c-44cf-a1d0-0457a747dccd" />

<img width="602" height="328" alt="image" src="https://github.com/user-attachments/assets/afe78737-53e5-44f1-8638-848c4f36ab32" />

### CI/CD

<img width="1713" height="814" alt="image" src="https://github.com/user-attachments/assets/60797096-6a09-4758-8434-9e8bac0f5e45" />

---

# Database Design

The application uses PostgreSQL with Django ORM.

## Main Entities

```text
Parent
  |
  | 1-to-many
  v
BookingRequest
  |
  | many-to-one
  v
LSAProfile
  |
  | many-to-many
  v
Skill
```

```text
BookingRequest
  |
  | one-to-one
  v
Payment
```

## Relationships

- A `Parent` can have multiple booking requests.
- An `LSAProfile` can have multiple booking requests.
- An `LSAProfile` can have multiple skills.
- A `Skill` can belong to multiple LSA profiles.
- Each `BookingRequest` has one associated `Payment`.

`PROTECT` is used on booking relationships to prevent accidental deletion of records that are referenced by historical bookings or payments.

The detailed database design is documented in:

```text
docs/02-database-design.md
```

---

# Query Optimization

The LSA search endpoint uses Django ORM relationship prefetching:

```python
LSAProfile.objects.prefetch_related("skills")
```

This prevents unnecessary database queries when retrieving the skills of multiple LSA profiles.

Without `prefetch_related()`, accessing skills for each LSA can result in an N+1 query pattern.

With `prefetch_related()`, Django retrieves the related skills efficiently and associates them with the corresponding LSA profiles in memory.

The `Skill.name` field is also unique, which prevents duplicate skill records.

---

# Mock Payment Integration

The project contains a dedicated payment service:

```text
bookings/services/payment.py
```

The service simulates communication with an external payment provider using Python's `requests` library.

The integration includes:

- External HTTP request handling
- Timeout handling
- Exception handling
- Payment success/failure states
- Payment reference generation
- Logging
- Booking state updates

The payment service is separated from the API view so that external integration logic does not become tightly coupled to request handling.

---

# Testing

The project contains automated tests covering successful, edge, and failure scenarios.

Run the test suite with:

```bash
python manage.py test
```

Current test result:

```text
Found 7 test(s).

.......

Ran 7 tests in 0.512s

OK
```

The tests cover important application behaviour including:

- LSA search
- Missing search parameters
- Booking creation
- Overlapping booking prevention
- Payment creation
- Payment success
- Payment failure

---

# CI/CD

GitHub Actions is configured to automatically run the Django test suite when changes are pushed to the repository or a pull request is created.

## Workflow

```text
.github/workflows/tests.yml
```

The CI pipeline:

1. Checks out the repository.
2. Sets up Python.
3. Starts a PostgreSQL service.
4. Installs project dependencies.
5. Runs the Django test suite.

The workflow has been successfully executed on GitHub with all tests passing.

---

# Project Structure

```text
learnmate/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── bookings/
│   ├── migrations/
│   ├── services/
│   │   └── payment.py
│   ├── admin.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── docs/
│   └── 02-database-design.md
│
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

---

# Setup Instructions

## 1. Clone the repository

```bash
git clone https://github.com/Dhanashree741/learnmate-booking-platform.git
cd learnmate-booking-platform
```

## 2. Create and activate a virtual environment

### Windows

```bash
python -m venv env
env\Scripts\activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Configure Environment Variables

Create a `.env` file in the project root containing the PostgreSQL database configuration:

```env
DB_NAME=learnmate
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

The `.env` file is excluded from version control.

## 5. Run Migrations

```bash
python manage.py migrate
```

## 6. Start the Development Server

```bash
python manage.py runserver
```

The API can then be accessed at:

```text
http://127.0.0.1:8000/
```

## 7. Run Tests

```bash
python manage.py test
```

---

# Technical Decisions

## Django REST Framework

Django REST Framework was selected because it provides structured REST API development, serializers, validation, HTTP status handling, and integration with Django ORM.

## PostgreSQL

PostgreSQL was selected as the relational database because the booking system requires structured relationships between parents, LSAs, skills, bookings, and payments.

## UUID Primary Keys

UUIDs are used as primary keys instead of sequential integer IDs to provide non-sequential resource identifiers for API-facing objects.

## Service Layer

Payment integration is isolated inside a service module so external payment logic remains separate from API request handling.

## Transactions

Database transactions are used where booking and payment operations must remain consistent.

## Query Optimization

`prefetch_related()` is used when retrieving LSA skills to avoid N+1 query behaviour.

---

# Author

**Dhanashree Shinde**

Python Backend Developer — Hiring Project
