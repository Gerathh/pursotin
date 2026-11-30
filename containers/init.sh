#!/bin/sh
set -eu
umask 077
if [ ! -s /client/credentials ]; then
    {
        echo "MQTT_PASSWORD=$(openssl rand -hex 32)"
        echo "PUBLISHER_PASSWORD=$(openssl rand -hex 32)"
        echo "OPERATOR_PASSWORD=$(openssl rand -hex 24)"
    } > /client/credentials.new
    mv /client/credentials.new /client/credentials
fi
. /client/credentials
if [ ! -s /broker/passwords ]; then
    printf 'board:%s\npublisher:%s\n' "$MQTT_PASSWORD" "$PUBLISHER_PASSWORD" > /broker/passwords.new
    mosquitto_passwd -U /broker/passwords.new
    mv /broker/passwords.new /broker/passwords
fi
if [ ! -s /broker/server.crt ]; then
    openssl req -x509 -newkey rsa:3072 -nodes -days 825 -subj /CN=broker -addext subjectAltName=DNS:broker -keyout /broker/server.key -out /broker/server.crt.new
    mv /broker/server.crt.new /broker/server.crt
fi
cp /broker/server.crt /client/ca.crt
printf '%s\n' '-u publisher' "-P $PUBLISHER_PASSWORD" '--cafile /client/ca.crt' > /client/mosquitto_pub
cat > /broker/mosquitto.conf <<'EOF'
listener 1886
allow_anonymous false
password_file /broker/passwords
acl_file /broker/acl
certfile /broker/server.crt
keyfile /broker/server.key
persistence true
persistence_location /retained/
EOF
printf '%s\n' 'user board' 'topic readwrite tulostin/+/+' 'user publisher' 'topic read tulostin/+/tila' 'topic write tulostin/+/+' > /broker/acl
chown -R mosquitto:mosquitto /broker /retained
chown -R pursotin:pursotin /client /data
chmod 0700 /client /data
