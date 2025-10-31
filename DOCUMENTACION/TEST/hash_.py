from passlib.context import CryptContext

# Copia exactamente tu configuración
_pwd = CryptContext(schemes=['bcrypt'], deprecated='auto')


def test_password_hashing():
    password = "admin123"

    print("=== PRUEBA DE HASHING ===")
    print(f"Contraseña original: {password}")

    # Generar hash
    hashed_password = _pwd.hash(password)
    print(f"Hash generado: {hashed_password}")

    # Verificar con el mismo hash
    is_valid = _pwd.verify(password, hashed_password)
    print(f"Verificación con mismo hash: {is_valid}")

    # Verificar con el hash que tienes en MongoDB
    hash_en_mongodb = "$2b$12$8eMJdXzcfS.5uC0OfYqH0elM1.fGg1LrYx6grO9a0ZlS8Db5GvJX."
    is_valid_mongo = _pwd.verify(password, hash_en_mongodb)
    print(f"Verificación con hash de MongoDB: {is_valid_mongo}")

    print("\n=== COMPARACIÓN ===")
    print(f"Hash en MongoDB: {hash_en_mongodb}")
    print(f"Hash nuevo:      {hashed_password}")
    print(f"¿Coinciden?: {hashed_password == hash_en_mongodb}")


# Ejecutar la prueba
if __name__ == "__main__":
    test_password_hashing()