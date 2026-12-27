from rest_framework_simplejwt.authentication import JWTAuthentication


class CookieOrHeaderJWTAuthentication(JWTAuthentication):
    """Authenticate via Authorization Bearer header or HttpOnly access_token cookie."""

    def authenticate(self, request):
        header = self.get_header(request)
        if header is not None:
            raw_token = self.get_raw_token(header)
            if raw_token is not None:
                validated_token = self.get_validated_token(raw_token)
                return self.get_user(validated_token), validated_token

        raw_cookie = request.COOKIES.get("access_token")
        if raw_cookie:
            try:
                validated_token = self.get_validated_token(raw_cookie)
                return self.get_user(validated_token), validated_token
            except Exception:
                return None
        return None
