import json
from typing import Any
import os
# Need to install through pip install bcrypt
# Add to requirements aswell as environment
import bcrypt 


# Hashing passwords and unhashing integrated

file_path = os.path.join('Json Data', 'users.json')

def register():
    username = input("Enter name: ")
    email = input("Enter email: ")
    password = input("Enter password: ")
    role = input("Enter role: ")

    password_bytes = password.encode('utf-8')
    password_hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())

    print("Sign up successful!")

    record = {
    "name": username,
    "email": email,
    "password": password,
    "hashed password": password_hashed.decode("utf-8"),
    "role": role
}

    data: list[dict[str, Any]] = []

    with open(file_path, "r") as json_file:
        existing = json.load(json_file)
        if isinstance(existing, list):
            data = existing

    data.append(record)

    with open (file_path, "w") as json_file:
        json.dump(data, json_file, indent=2)
    

def login():
    email = input("Enter email: ")
    password = input("Enter password: ")

    with open (file_path, "r") as json_file:
        print("File found")
        json_data = json.load(json_file)

    for u in json_data:
        if u['email'] == email:
            stored_hash = u['hashed password'].encode("utf-8")
            password_bytes = password.encode("utf-8")

            if bcrypt.checkpw(password_bytes, stored_hash):
                print(f"Welcome {u['name']}")
                print(u['role'])
                return
            else:
                print("Incorrect password")
                return
    print("Email does not exist")

question = int(input("1. Create Account\n2. Login\n"))

if question == 1:
    register()

elif question == 2:
    login()

else:
    print("pluh")