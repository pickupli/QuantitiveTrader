from django.http import JsonResponse
from StockFilterApp.views_decorator.ajax_wrapper import portal_check,wrap_pager
from django.conf import settings
import os

# 读取所有过滤器基本信息
def list_logs_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        log_file_list = []
        #settings.STATIC_URL = 'static/'
        with os.scandir(settings.LOGGING_DIR) as entries:
            for entry in entries:
                # 判断是否是文件
                if entry.is_file():
                    log_file_list.append((entry.name,entry.path,entry.stat().st_size))
                # 判断是否是文件夹
                #elif entry.is_dir():
                #    print(f'文件夹: {entry.name}')
        rtnJson = {'AJAX_RESULT': True, 'LOGS_LIST':log_file_list}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)  

def del_log_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        target_file = params['target_file']
        #settings.STATIC_URL = 'static/'
        os.remove(target_file)
        rtnJson = {'AJAX_RESULT': True}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)  