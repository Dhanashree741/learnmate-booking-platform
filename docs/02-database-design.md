# Database Design

## Purpose

LearnMate uses a normalized relational schema to represent parents,
Learning Support Assistants (LSAs), skills, booking requests, and
payments.

## Entities

### Parent

Represents a parent using the platform to request an LSA session.

Fields:
- `id`: UUID primary key
- `name`: Parent's name
- `email`: Unique email address
- `phone`: Contact number
- `created_at`: Account creation timestamp

### LSAProfile

Represents a Learning Support Assistant available for bookings.

Fields:
- `id`: UUID primary key
- `name`: LSA name
- `email`: Unique email address
- `bio`: Optional profile description
- `hourly_rate`: Decimal monetary value
- `is_active`: Whether the LSA currently accepts bookings
- `created_at`: Profile creation timestamp

### Skill

Represents a skill supported by LSAs.

Fields:
- `id`: UUID primary key
- `name`: Unique skill name

### BookingRequest

Represents a parent's request to book an LSA.

Fields:
- `id`: UUID primary key
- `parent`: Foreign key to Parent
- `lsa`: Foreign key to LSAProfile
- `start_time`: Session start
- `end_time`: Session end
- `status`: Pending payment, confirmed, or cancelled
- `created_at`: Booking creation timestamp

### Payment

Represents the payment associated with a booking.

Fields:
- `id`: UUID primary key
- `booking`: One-to-one relationship with BookingRequest
- `payment_reference`: Unique external payment identifier
- `amount`: Decimal monetary value
- `status`: Pending, success, or failed
- `created_at`: Payment creation timestamp

## Relationships

- One Parent can have many BookingRequests.
- One LSAProfile can have many BookingRequests.
- One LSAProfile can have many Skills.
- One Skill can belong to many LSAProfiles.
- One BookingRequest has one Payment.

## Data Integrity Decisions

- UUIDs are used as primary keys.
- Parent and LSA records are protected from deletion when related
  bookings exist.
- Booking and payment states are restricted using predefined choices.
- Booking times must satisfy `end_time > start_time`.
- Overlapping bookings for the same LSA will be rejected at the
  application level.
- Monetary values use Decimal rather than floating-point values.

## Query Optimization

The LSA search endpoint will use Django ORM relationship
optimization such as `prefetch_related()` to avoid unnecessary
N+1 queries when retrieving related skills.

## Indexes

The `BookingRequest` table contains a composite index on:

`lsa`, `start_time`, `end_time`

This supports the booking availability and overlap checks that
filter bookings by LSA and session time.

A separate index is created on `status` for efficient filtering
of bookings by lifecycle state.

Indexes are intentionally limited to fields involved in frequent
query patterns rather than being added indiscriminately.

## N+1 Query Prevention

The LSA search endpoint retrieves each LSA's related skills.

A naive implementation can cause an N+1 query pattern where one
query retrieves the LSAs and an additional query is executed for
each LSA when accessing its skills.

The implementation uses Django's `prefetch_related("skills")` so
that related skills are loaded efficiently rather than querying
the database separately for every LSA.

This is particularly important as the number of LSAs grows.