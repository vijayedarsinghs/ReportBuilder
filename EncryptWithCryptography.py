from cryptography.fernet import Fernet
import json

# Generate a key (save this securely!)
key = Fernet.generate_key()
print(key)
with open("d:\secret.key", "wb") as f:
    f.write(key)
cipher = Fernet(key)

    
# Encrypt credentials
credentials = {
    "username": "uia90906",
    "password": "xxxxxx"
}
encrypted = cipher.encrypt(json.dumps(credentials).encode())

# Save to OneDrive
with open(r"d:\encrypted_creds.bin", "wb") as f:
    f.write(encrypted)

# # Later, decrypt and load
# with open(r"OneDrive\path\to\encrypted_creds.bin", "rb") as f:
#     encrypted_data = f.read()
# decrypted = json.loads(cipher.decrypt(encrypted_data).decode())
# print("Username:", decrypted["username"])