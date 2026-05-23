from tkinter.messagebox import NO
from django.http import JsonResponse
from StockFilterApp.views_decorator.ajax_wrapper import portal_check,wrap_pager
from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl
from StockFilterApp.filter_factory.Filter_William import StockWilliamsRateFilterDeamon
from StockFilterApp.filter_factory.Filter_Vibration import StockVibrationRateFilterDeamon
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
from StockFilterApp.filter_factory.FilterDeamonFactory import FilterDeamonFactory


# 读取已经计算完成的结果
def get_result_record_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        #page_size = params['page_size']
        #page_num = params['page_num']
        #start_index = (page_num-1)*page_size
        indicator = params['indicator']
        rec_list = StockFilterRecordTbl.objects.filter(job_indicator=indicator).order_by('-date_1_filter')
        rtn_list= []
        for buf_p in rec_list:
            rtn_map = buf_p.to_filter_record_dict()
            buf_worker =FilterDeamonFactory.get_Filter_Deamon_By_Id (buf_p.id_record)
            if buf_worker!=None:             
                rtn_map.update({'WORKER_INFO':buf_worker.to_filter_worker_info_dict()})
                rtn_map.update({'WORKER_STATUS':1})
            else:
                rtn_map.update({'WORKER_INFO':{}})
                rtn_map.update({'WORKER_STATUS':0})
            rtn_list.append(rtn_map)
        rtnJson = {'AJAX_RESULT': True, 'RECORD_RESULT': rtn_list}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


# 读取已经计算完成的威廉指数结果
def get_william_result_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        rtnJson = get_result_record_json(params,StockWilliamsRateFilterDeamon._WR_TYPE,StockWilliamsRateFilterDeamon)
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


# 读取已经计算完成的震动指数结果
def get_vibration_result_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        rtnJson = get_result_record_json(params,StockWilliamsRateFilterDeamon._VIVRATION_TYPE,StockVibrationRateFilterDeamon)
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


def get_result_record_json(params,filter_name,classN):
    rtn_list=[]
    target_type = params['target_type']
    page_size = params['page_size']
    page_num = params['page_num']
    start_index = (page_num-1)*page_size
    if target_type =='done':
        rec_list = StockFilterRecordTbl.objects.filter(name_filter=filter_name,job_indicator=1).order_by('-date_1_filter')[start_index:(page_size+start_index)]
        t_count = StockFilterRecordTbl.objects.filter(name_filter=filter_name,job_indicator=1).count()
        for buf_p in rec_list:
            rtn_list.append(buf_p.to_filter_record_dict())
    else:
        rec_list = StockFilterRecordTbl.objects.filter(name_filter=filter_name,job_indicator=0).order_by('-date_1_filter')[start_index:(page_size+start_index)]
        t_count = StockFilterRecordTbl.objects.filter(name_filter=filter_name,job_indicator=0).count()
        # 如果是未结束的任务 则 附加机器人信息再记录上面
        for buf_p in rec_list:
            rtn_map = buf_p.to_filter_record_dict()
            buf_worker =FilterDeamonFactory.get_Filter_Deamon_By_Id (buf_p.id_record)
            if buf_worker!=None:             
                rtn_map.update({'WORKER_INFO':buf_worker.to_filter_worker_info_dict()})
                rtn_map.update({'WORKER_STATUS':1})
            else:
                rtn_map.update({'WORKER_INFO':{}})
                rtn_map.update({'WORKER_STATUS':0})
            rtn_list.append(rtn_map)
    rtnJson = {'AJAX_RESULT': True, 'FILTED_RESULT': rtn_list}
    rtnJson.update(wrap_pager(t_count, page_size, page_num))

    return rtnJson


# 读取已经计算完成的威廉指数结果
def get_result_detail_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        record_id = int(params['record_id'])
        #page_size = params['page_size']
        #page_num = params['page_num']
        #start_index = (page_num-1)*page_size
        rec_list = StockFiltedDetailTbl.objects.filter(code_rec=record_id,is_qualified=1) # [start_index:(page_size+start_index)]
        rtn_list = []
        for buf_p in rec_list:
            rtn_list.append(buf_p.to_filted_detail_dict())
        target_rec = StockFilterRecordTbl.objects.get(id_record = record_id)
        rtnJson = {'AJAX_RESULT': True, 'DETAIL_LIST': rtn_list,'RECORD_INFO':target_rec.to_filter_record_dict()}
        #rtnJson.update(wrap_pager(t_count, page_size, page_num))
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)    