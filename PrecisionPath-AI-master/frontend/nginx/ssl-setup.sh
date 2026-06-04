#!/bin/bash
set -e

# This script sets up SSL certificates for the nginx server
# It will use provided certificates or generate self-signed ones if they don't exist

CERT_DIR="/etc/nginx/ssl"
CERT_FILE="$CERT_DIR/cert.pem"
KEY_FILE="$CERT_DIR/key.pem"
DH_PARAMS="$CERT_DIR/dhparam.pem"

# Create directory if it doesn't exist
mkdir -p $CERT_DIR

echo "Setting up SSL certificates for Nginx..."

# Check if we have mounted certificates from Kubernetes secrets
if [ -f "/ssl/tls.crt" ] && [ -f "/ssl/tls.key" ]; then
    echo "Using provided Kubernetes TLS secrets"
    cp /ssl/tls.crt $CERT_FILE
    cp /ssl/tls.key $KEY_FILE
    chmod 600 $KEY_FILE
# Check if we have traditional cert/key files
elif [ -f "/ssl/cert.pem" ] && [ -f "/ssl/key.pem" ]; then
    echo "Using provided SSL certificates"
    cp /ssl/cert.pem $CERT_FILE
    cp /ssl/key.pem $KEY_FILE
    chmod 600 $KEY_FILE
else
    # Check if we need to generate certificates
    if [ ! -f "$CERT_FILE" ] || [ ! -f "$KEY_FILE" ]; then
        echo "Generating self-signed SSL certificate"
        
        # Generate a self-signed certificate with stronger settings
        openssl req -x509 -nodes -days 365 -newkey rsa:4096 \
          -keyout $KEY_FILE -out $CERT_FILE \
          -subj "/C=US/ST=State/L=City/O=PrecisionPath AI/CN=localhost" \
          -addext "subjectAltName = DNS:localhost,DNS:precisionpathai.local,IP:127.0.0.1"
        
        chmod 600 $KEY_FILE
        echo "Self-signed certificate generated"
    else
        echo "SSL certificates already exist"
    fi
fi

# Generate DH parameters for improved security if they don't exist
if [ ! -f "$DH_PARAMS" ]; then
    echo "Generating DH parameters (this might take a while)..."
    openssl dhparam -out $DH_PARAMS 2048
    echo "DH parameters generated"
fi

# Verify certificates
echo "Verifying SSL certificate..."
openssl x509 -in $CERT_FILE -text -noout | grep "Subject:"

echo "SSL setup completed successfully"
    fi
fi

# Set proper permissions
chmod 600 $KEY_FILE
chmod 644 $CERT_FILE

echo "SSL setup complete"