# TaskFlow (Docker siz) nginx konfiguratsiyasi. scripts/native-setup.ps1 yozadi.
worker_processes 1;
events { worker_connections 512; }

http {
    include       mime.types;
    default_type  application/octet-stream;
    sendfile      on;
    server_tokens off;

    server {
        listen __HTTP__;
        server_name _;
        return 301 https://$host:__HTTPS__$request_uri;
    }

    server {
        listen __HTTPS__ ssl;
        server_name _;
        root __WEB__;
        index index.html;
        client_max_body_size 12m;

        ssl_certificate     __CERT__;
        ssl_certificate_key __KEY__;
        ssl_protocols TLSv1.2;
        ssl_prefer_server_ciphers on;

        add_header X-Content-Type-Options nosniff always;
        add_header X-Frame-Options SAMEORIGIN always;

        location /api/  { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header X-Real-IP $remote_addr; }
        location /admin/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme; }
        location /static/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; }

        location /assets/ {
            try_files $uri =404;
            expires 30d;
        }

        location / {
            try_files $uri $uri/ /index.html;
        }
    }
}
