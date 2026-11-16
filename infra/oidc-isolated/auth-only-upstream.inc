# Fixed FUTURE isolated endpoint. Never change to DEV :8001 or legacy :8000.
proxy_pass http://127.0.0.1:8002;
proxy_http_version 1.1;
proxy_next_upstream off;
proxy_redirect off;
proxy_cache off;
proxy_buffering off;
proxy_connect_timeout 3s;
proxy_read_timeout 30s;
proxy_send_timeout 10s;

# Explicit allowlist: arbitrary client Forwarded/X-Forwarded-* headers cannot
# reach FastAPI. Do not use $proxy_add_x_forwarded_for or copy client Host.
proxy_pass_request_headers off;
proxy_set_header Host "localhost:4443";
proxy_set_header X-Forwarded-Proto "https";
proxy_set_header X-Forwarded-For $remote_addr;
proxy_set_header Connection "";
proxy_set_header Accept $http_accept;
proxy_set_header Authorization $http_authorization;
proxy_set_header Cookie $http_cookie;
proxy_set_header Origin $http_origin;
proxy_set_header Sec-Fetch-Site $http_sec_fetch_site;

# All five routes have no request body. Callback code/state remain in the
# original query string: proxy_pass has NO URI/rewrite. Set-Cookie is unchanged.
proxy_pass_request_body off;
proxy_set_header Content-Length "";
