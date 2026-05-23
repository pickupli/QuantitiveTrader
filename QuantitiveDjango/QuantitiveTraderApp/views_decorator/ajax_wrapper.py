from django.http import JsonResponse
from django.contrib import auth
from StockFilterApp import views
import json
import logging


# 前端装饰器
def portal_check(view_biz):
    def _portal_check(request):
        try:
            # start_time =datetime.now()
            request_params = {}
            request_params = json.loads(request.body.decode("utf-8"))
            cur_user = auth.get_user(request)
            ip = views.get_client_ip(request)
            rtn_map  = view_biz(request, cur_user, ip, request_params)
            return rtn_map
        except Exception as e:
            import traceback
            logger = logging.getLogger('stock-filter-logger')
            logger.error(traceback.format_exc())
            return JsonResponse({'AJAX_RESULT':False,'ERR_MSG':e.__str__()})
    return _portal_check


def wrap_pager(total_size, page_size, page_num):
    return {"PAGER": [total_size,page_size,page_num]}
