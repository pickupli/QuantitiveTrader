from django.shortcuts import render
from StockFilterApp.refresher import BasicDataPortal
# Create your views here.


def get_client_ip(request):
    try:
        real_ip = request.META['HTTP_X_FORWARDED_FOR']
        regip = real_ip.split(",")[0]
    except:
        try:
            regip = request.META['REMOTE_ADDR']
        except:
            regip = ""
    return regip

BasicDataPortal.init_web_starter()