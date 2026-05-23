from tkinter.messagebox import NO
from django.http import JsonResponse
from StockFilterApp.views_decorator.ajax_wrapper import portal_check,wrap_pager
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
from StockFilterApp.refresher import BasicDataPortal
from StockFilterApp.refresher import RefresherStatusReport
from StockFilterApp.util import rabbit_deamon

# 读取所有过滤器基本信息
def get_filter_basic_info_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        filter_name_dict = StockFilterBasicDeamon.Filter_Name_Map
        filter_info_dict = StockFilterBasicDeamon.Filter_Parameter_Name_Map
        rtnJson = {'AJAX_RESULT': True, 'FILTER_NAME_DICT':filter_name_dict, 'FILTER_INFO_DICT':filter_info_dict}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)    


# 读取各个refresher的 job 队列长度
def get_basic_refresher_job_size_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        target_index = params['target_index'];
        target_que_name = params['target_que_name'];
        job_size = rabbit_deamon.get_queue_size_rabbit(target_que_name)
        rtnJson = {'AJAX_RESULT': True, 'REFRESHER_JOB_SIZE':job_size}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


# 读取各种基本信息REFRESHER 的WORKER INFO
def get_basic_refresher_info_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        rtnJson = {'AJAX_RESULT': True, 'REFRESHER_INFO_DICT':BasicDataPortal.get_baisc_deamon_infos()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)    


# 读取各种基本信息REFRESHER 的WORKER INFO
def start_basic_refresher_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        target_worker_index = params['target_index']
        BasicDataPortal.start_refresher_worker(target_worker_index)
        rtnJson = {'AJAX_RESULT': True, 'REFRESHER_INDEX':target_worker_index}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)    

# 停止一个refresher worker
def stop_basic_refresher_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        target_worker_index = params['target_index']
        BasicDataPortal.stop_refresher_worker(target_worker_index)        
        rtnJson = {'AJAX_RESULT': True, 'REFRESHER_INDEX':target_worker_index}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


# 停止一个refresher worker
def clear_basic_refresher_job_queue_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        target_worker_index = params['target_index']
        BasicDataPortal.clear_refresher_worker_job_queue(target_worker_index)        
        rtnJson = {'AJAX_RESULT': True, 'REFRESHER_INDEX':target_worker_index}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

# 当前各个历史数据的刷新情况
def get_daily_refresh_report_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):    
        
        his_list = RefresherStatusReport.Get_Trans_His_Daily_Report()
        cal_list = RefresherStatusReport.Get_Calculated_Rate_Daily_Report()
        his_list.extend(cal_list)
        rtnJson = {'AJAX_RESULT': True, 'REFRESH_REPORT':his_list}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

#  读取最新日期为某一日的 所有个股列表
def get_stock_list_by_lasted_date_ajax(request)->list:
    @portal_check
    def biz_view(req, cur_user, ip,params):    
        tbl_name = params['tbl_name']
        target_date = params['target_date']
        rtn_list = RefresherStatusReport.Get_stock_list_by_lasted_date(tbl_name,target_date)
        rtnJson = {'AJAX_RESULT': True, 'STOCK_LIST':rtn_list}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)