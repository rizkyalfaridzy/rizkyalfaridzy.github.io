auth_request /oauth2/auth;
auth_request_set $token $upstream_http_x_auth_request_access_token;
auth_request_set $cookie_baru $upstream_http_set_cookie;
add_header Set-Cookie $cookie_baru;
