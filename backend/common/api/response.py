from rest_framework.response import Response


def success(data, *, status=200, message=None):
    payload = {"data": data}
    if message:
        payload["message"] = message
    return Response(payload, status=status)
