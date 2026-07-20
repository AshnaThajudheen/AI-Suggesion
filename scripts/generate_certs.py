import os
from datetime import datetime, timedelta, timezone
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

def generate_self_signed_cert():
    certs_dir = "docker/nginx/certs"
    os.makedirs(certs_dir, exist_ok=True)
    
    # 1. Generate private key
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    
    key_path = os.path.join(certs_dir, "server.key")
    with open(key_path, "wb") as f:
        f.write(
            key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
    print(f"Private key saved to {key_path}")
        
    # 2. Generate self-signed certificate
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
    ])
    
    now = datetime.now(timezone.utc)
    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        now - timedelta(days=1)  # start 1 day back to avoid time skew issues
    ).not_valid_after(
        now + timedelta(days=365)  # valid for 1 year
    ).add_extension(
        x509.SubjectAlternativeName([x509.DNSName("localhost")]),
        critical=False,
    ).sign(key, hashes.SHA256())
    
    cert_path = os.path.join(certs_dir, "server.crt")
    with open(cert_path, "wb") as f:
        f.write(
            cert.public_bytes(serialization.Encoding.PEM)
        )
    print(f"Certificate saved to {cert_path}")
    print("Self-signed SSL/TLS certificates generated successfully.")

if __name__ == "__main__":
    generate_self_signed_cert()
