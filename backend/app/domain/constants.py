from enum import Enum

FINE_PER_DAY_INR = 5
LOAN_PERIOD_DAYS = 7
# Warning mails: day 6 and day 7 after issue, i.e. 1 and 0 days before the due date.
REMINDER_DAYS_BEFORE_DUE = (1, 0)
ANALYTICS_RANGES = {"1d": 1, "7d": 7, "1m": 30, "3m": 91, "6m": 182, "1y": 365}

BRANCH_NAMES = {
    "CO": "Computer Engineering",
    "IT": "Information Technology",
    "ME": "Mechanical Engineering",
    "CE": "Civil Engineering",
    "EE": "Electrical Engineering",
}


class Role(str, Enum):
    ADMIN = "admin"
    LIBRARIAN = "librarian"
    USER = "user"


class LoanStatus(str, Enum):
    ISSUED = "Issued"
    RETURNED = "Returned"


class RequestStatus(str, Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    FULFILLED = "Fulfilled"


# Which statuses the admin may move a book request to.
REQUEST_TRANSITIONS = {
    RequestStatus.PENDING: {RequestStatus.APPROVED, RequestStatus.REJECTED},
    RequestStatus.APPROVED: {RequestStatus.FULFILLED, RequestStatus.REJECTED},
}


class PaymentStatus(str, Enum):
    SUBMITTED = "Submitted"
    VERIFIED = "Verified"
    REJECTED = "Rejected"


class PostStatus(str, Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
