import io
import os
import re
from PIL import Image, UnidentifiedImageError

from src.repositories.identity_repository import StudentRepository

_PHONE_RE = re.compile(r"^[+\d][\d\s\-()]{5,14}$")
_SAFE_STEM_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_student_repo = StudentRepository()


class StudentDomainError(ValueError):
    pass


class Student:
    def __init__(
        self,
        studentID=None,
        userID=None,
        fullName=None,
        phoneNumber=None,
        major=None,
        cohortYear=None,
        bio=None,
        profilePicture=None,
    ):
        self.studentID = studentID
        self.userID = userID
        self.fullName = fullName
        self.phoneNumber = phoneNumber
        self.major = major
        self.cohortYear = cohortYear
        self.bio = bio
        self.profilePicture = profilePicture

    def to_dict(self):
        return {
            "studentID": self.studentID,
            "userID": self.userID,
            "fullName": self.fullName,
            "phoneNumber": self.phoneNumber,
            "major": self.major,
            "cohortYear": self.cohortYear,
            "bio": self.bio,
            "profilePicture": self.profilePicture,
        }

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(**dict(row))

    @classmethod
    def getByUserId(cls, user_id):
        return cls.from_row(_student_repo.get_by_user_id(user_id))

    @classmethod
    def getByStudentId(cls, student_id):
        return cls.from_row(_student_repo.get_by_student_id(student_id))

    @classmethod
    def updateProfile(cls, student_id, phone_number=None, major=None, cohort_year=None, bio=None):
        clean_phone = None
        if phone_number is not None and str(phone_number).strip():
            clean_phone = str(phone_number).strip()
            if len(clean_phone) > 15 or not _PHONE_RE.match(clean_phone):
                raise StudentDomainError("Phone number must be valid and at most 15 characters.")

        clean_major = None
        if major is not None and str(major).strip():
            clean_major = str(major).strip()
            if len(clean_major) > 50:
                raise StudentDomainError("Major must be at most 50 characters.")

        clean_cohort = None
        if cohort_year is not None and str(cohort_year).strip() != "":
            try:
                clean_cohort = int(cohort_year)
            except (TypeError, ValueError) as exc:
                raise StudentDomainError("Cohort year must be an integer between 2020 and 2030.") from exc
            if clean_cohort < 2020 or clean_cohort > 2030:
                raise StudentDomainError("Cohort year must be between 2020 and 2030.")

        clean_bio = None
        if bio is not None:
            if not isinstance(bio, str):
                raise StudentDomainError("Bio must be text.")
            if len(bio) > 500:
                raise StudentDomainError("Bio must be at most 500 characters.")
            clean_bio = bio

        row = _student_repo.update_profile(
            student_id=student_id,
            phone_number=clean_phone,
            major=clean_major,
            cohort_year=clean_cohort,
            bio=clean_bio,
        )
        return cls.from_row(row)

    @staticmethod
    def validateAvatar(file_stream, filename, max_bytes=2 * 1024 * 1024):
        if file_stream is None:
            raise StudentDomainError("No avatar file provided.")

        file_stream.seek(0)
        data = file_stream.read(max_bytes + 1)
        file_stream.seek(0)

        if not data:
            raise StudentDomainError("Uploaded file is empty.")
        if len(data) > max_bytes:
            raise StudentDomainError("Avatar file exceeds the 2MB limit.")

        is_jpeg = data.startswith(b"\xff\xd8\xff")
        is_png = data.startswith(b"\x89PNG\r\n\x1a\n")
        if not (is_jpeg or is_png):
            raise StudentDomainError("Only valid JPEG and PNG images are allowed.")

        try:
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
            with Image.open(io.BytesIO(data)) as img:
                fmt = img.format
                width, height = img.size
        except (UnidentifiedImageError, OSError, SyntaxError) as exc:
            raise StudentDomainError("Corrupted or invalid image file.") from exc

        if fmt not in ("JPEG", "PNG"):
            raise StudentDomainError("Only JPEG and PNG images are allowed.")

        ext = "jpg" if fmt == "JPEG" else "png"
        base_name = os.path.basename(filename or "avatar")
        stem = os.path.splitext(base_name)[0]
        safe_stem = _SAFE_STEM_RE.sub("_", stem).strip("_") or "avatar"
        sanitized_filename = f"{safe_stem[:60]}.{ext}"

        return {
            "format": fmt,
            "extension": ext,
            "size_bytes": len(data),
            "width": width,
            "height": height,
            "sanitized_filename": sanitized_filename,
        }

    @classmethod
    def updateProfilePicture(cls, student_id, relative_path):
        if not isinstance(relative_path, str) or not relative_path.strip() or len(relative_path.strip()) > 255:
            raise StudentDomainError("Profile picture path must be a non-empty string of at most 255 characters.")
        clean_path = relative_path.strip()
        return cls.from_row(_student_repo.update_avatar(student_id, clean_path))

    @classmethod
    def getDashboardData(cls, student_id):
        return _student_repo.fetch_dashboard_aggregates(student_id)
