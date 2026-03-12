from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from fastapi import Request, UploadFile, HTTPException, status
import models, schemas
import boto3
import jwt
from datetime import datetime
import requests
import math
import random
import asyncio
from pathlib import Path
from pathlib import Path
from jinja2 import Template, Environment, FileSystemLoader, select_autoescape
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


async def get_attendance(request: Request, db: Session):

    query = db.query(models.Attendance)

    attendance_all = query.all()
    attendance_all = (
        [new_data.to_dict() for new_data in attendance_all]
        if attendance_all
        else attendance_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_all": attendance_all},
    }
    return res


async def get_attendance_id(request: Request, db: Session, id: Union[int, float]):

    query = db.query(models.Attendance)
    query = query.filter(and_(models.Attendance.id == id))

    attendance_one = query.first()

    attendance_one = (
        (
            attendance_one.to_dict()
            if hasattr(attendance_one, "to_dict")
            else vars(attendance_one)
        )
        if attendance_one
        else attendance_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_one": attendance_one},
    }
    return res


async def post_attendance(
    request: Request,
    db: Session,
    raw_data: schemas.PostAttendance,
):
    email: str = raw_data.email
    enrollment: str = raw_data.enrollment
    subject: str = raw_data.subject

    record_to_be_added = {"email": email, "subject": subject, "enrollment": enrollment}
    new_attendance = models.Attendance(**record_to_be_added)
    db.add(new_attendance)
    db.commit()
    db.refresh(new_attendance)
    attendance_inserted_record = new_attendance.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_inserted_record": attendance_inserted_record},
    }
    return res


async def put_attendance_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAttendanceId,
):
    id: Union[int, float] = raw_data.id
    email: str = raw_data.email
    enrollment: str = raw_data.enrollment
    subject: str = raw_data.subject

    query = db.query(models.Attendance)
    query = query.filter(and_(models.Attendance.id == id))
    attendance_edited_record = query.first()

    if attendance_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "subject": subject,
            "enrollment": enrollment,
        }.items():
            setattr(attendance_edited_record, key, value)

        db.commit()

        db.refresh(attendance_edited_record)

        attendance_edited_record = (
            attendance_edited_record.to_dict()
            if hasattr(attendance_edited_record, "to_dict")
            else vars(attendance_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_edited_record": attendance_edited_record},
    }
    return res


async def delete_attendance_id(request: Request, db: Session, id: Union[int, float]):

    query = db.query(models.Attendance)
    query = query.filter(and_(models.Attendance.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        attendance_deleted = record_to_delete.to_dict()
    else:
        attendance_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_deleted": attendance_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_otp_email_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthOtpEmailLogin,
):
    email: str = raw_data.email

    login_status: str = "Login initiated"

    random_otp = random.randint(int(100000), int(999999))

    record_to_be_added = {"otp": random_otp, "email": email}
    new_mayson_platform_auth_otp = models.MaysonPlatformAuthOtp(**record_to_be_added)
    db.add(new_mayson_platform_auth_otp)
    db.commit()
    db.refresh(new_mayson_platform_auth_otp)
    post_user_otp = new_mayson_platform_auth_otp.to_dict()

    random_string = str(random_otp)

    email_body = "dear_user_code" + " " + random_string + " " + "end_user_code"

    msg = MIMEMultipart()
    msg["From"] = "abhigyan.pal@backstract.io"
    msg["To"] = raw_data.email
    msg["Subject"] = "Mayson User Registeration"
    jinja_env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = jinja_env.get_template("otp.html")
    body = template.render(otp=random_string)
    msg.attach(MIMEText(body, "html"))
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login("abhigyan.pal@backstract.io", "oxwdkgqzafxcxmuw")
    server.sendmail("abhigyan.pal@backstract.io", raw_data.email, msg.as_string())
    server.quit()

    login_status = "OTP sent to email. Please verify login by going to /verify"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"login_status": login_status},
    }
    return res


async def post_platform_auth_package_mayson_auth_otp_email_verify(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthOtpEmailVerify,
):
    email: str = raw_data.email
    otp: str = raw_data.otp

    query = db.query(models.MaysonPlatformAuth)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    latest_user = {}  # Creating new dict

    # update latest user

    try:
        latest_user = (
            db.query(models.MaysonPlatformAuthOtp)
            .order_by(models.MaysonPlatformAuthOtp.created_at.desc())
            .limit(1)
            .first()
        )

        latest_user = latest_user.to_dict() if latest_user else None
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    # http exception if otp not match

    try:
        if latest_user["otp"] != otp:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Unauthorized. OTP Verification failed for user.",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.MaysonPlatformAuth)
    query = query.filter(and_(models.MaysonPlatformAuth.email == email))

    user_otp = query.first()

    user_otp = (
        (user_otp.to_dict() if hasattr(user_otp, "to_dict") else vars(user_otp))
        if user_otp
        else user_otp
    )

    import jwt
    from datetime import timezone

    secret_key = """qwertyuiopasdfghjkl12"""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 10080),
        "data": latest_user,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    res = {"status": 200, "message": "Login successful", "data": {"jwt": generated_jwt}}
    return res
