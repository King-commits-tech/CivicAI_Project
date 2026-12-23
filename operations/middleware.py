class ResponseSafety:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        response=self.get_response(request)
        response['Permissions-Policy']='geolocation=(self), microphone=(self), camera=(self)'
        if not request.path.startswith('/static/'):
            response['Cache-Control']='no-store'
        return response
