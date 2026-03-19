from mysql.connector import connect, Error

try:
    with connect(
        host="localhost",
        user="root",
        password="Thunderbolt10",
    ) as connection:
        with connection.cursor() as cursor:
            try:
                create_db_query = "CREATE DATABASE userinfo"
                cursor.execute(create_db_query)
            except:
                print("Database already exists")
            try:
                cursor.execute("USE userinfo")
                create_table_query = "CREATE TABLE users(" \
                                                        "email INT AUTO_INCREMENT PRIMARY KEY," \
                                                        "name VARCHAR(50)," \
                                                        "password VARChAR(50)," \
                                                        "role VARCHAR(50))"
                with connection.cursor() as cursor:
                    cursor.execute(create_table_query)
            except:
                print("Table already exists")

            # Creating account

            try:
                email = input("Enter email: ")
                name = input("Enter name: ")
                password = input("Enter password: ")
                role = input("Enter role: ")

                create_user_query = "INSERT INTO users (email, name, password, role) VALUES ({email}, {name}, {password}, {role})"
                cursor.execute(create_user_query)

            except:
                print("User already exists")
except Error as e:
    print(e)

