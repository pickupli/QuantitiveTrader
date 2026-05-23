from django.http import JsonResponse
from StockFilterApp.views_decorator.ajax_wrapper import portal_check
from StockFilterApp.filter_factory.Filter_William import StockWilliamsRateFilterDeamon
from StockFilterApp.filter_factory.Filter_Vibration import StockVibrationRateFilterDeamon
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
from StockFilterApp.filter_factory.FilterDeamonFactory import FilterDeamonFactory


# 开始一个任务各个类型通配
def start_new_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        name_market = '' #params['name_market']
        src_recd_id = params['src_recd_id']
        target_type = params['target_filter_type']
        if target_type==StockFilterBasicDeamon._WR_TYPE:
            wr_param = params['wr_param']
            b_wr = int(wr_param['thresh_hold_b'])
            t_wr = int(wr_param['thresh_hold_t'])
            if b_wr>=t_wr:
                raise Exception('低值[%d]不能大于等于高值[%d]'%(b_wr,t_wr))
            target_worker = FilterDeamonFactory.get_Filter_Deamon(src_recd_id,StockFilterBasicDeamon._WR_TYPE,'',wr_param['target_date'],int(wr_param['span']),b_wr,t_wr)
            target_worker.start()
        elif target_type==StockFilterBasicDeamon._KDJ_TYPE:
            kdj_param = params['kdj_param']
            target_worker = FilterDeamonFactory.get_Filter_Deamon(src_recd_id,StockFilterBasicDeamon._KDJ_TYPE,'',kdj_param['target_date'],int(kdj_param['span']),int(kdj_param['thresh_hold_b']),int(kdj_param['thresh_hold_t']))
            target_worker.start()

        elif target_type==StockFilterBasicDeamon._VIVRATION_TYPE:
            vibration_param = params['vibration_param']
            target_worker = FilterDeamonFactory.get_Filter_Deamon(src_recd_id,StockFilterBasicDeamon._VIVRATION_TYPE,'',vibration_param['target_date'],int(vibration_param['span']),int(vibration_param['thresh_hold']),0)
            target_worker.start()
        elif target_type==StockFilterBasicDeamon._DIVIDEND_TYPE:
            divident_param = params['divident_param']
            year_param = divident_param['target_year']+'-01-01'
            target_worker = FilterDeamonFactory.get_Filter_Deamon(src_recd_id,StockFilterBasicDeamon._DIVIDEND_TYPE,'',year_param,1,int(divident_param['thresh_hold']),0)
            target_worker.start()
        else:
            raise Exception('[%s] 未知筛选类型' % target_type)
        rtnJson = {'AJAX_RESULT': True, 'NEW_WORKER_INFO': target_worker.to_filter_worker_info_dict()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)



def start_william_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        name_market = '' #params['name_market']
        end_day = params['end_day']
        wr_span = params['wr_span']
        wr_threshhold = params['wr_threshhold']
        target_worker = FilterDeamonFactory.get_Filter_Deamon(StockFilterBasicDeamon._WR_TYPE,'',end_day,wr_span,wr_threshhold)
        target_worker.start()
        rtnJson = {'AJAX_RESULT': True, 'WILLIAM_WORKER': target_worker.to_filter_worker_info_dict()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

def start_vibration_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        name_market = '' #params['name_market']
        end_day = params['end_day']
        vib_span = int(params['vib_span'])
        vb_threshhold = int(params['vib_threshhold']) 
        target_worker = FilterDeamonFactory.get_Filter_Deamon(StockFilterBasicDeamon._VIVRATION_TYPE ,'',end_day,vib_span,vb_threshhold)
        if not target_worker.is_alive():
            target_worker.start()
        else:
            raise Exception('已经运行中,重复提交')
        rtnJson = {'AJAX_RESULT': True, 'WILLIAM_WORKER': target_worker.to_filter_worker_info_dict()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

#分红过滤器
def start_divident_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        name_market = '' #params['name_market']
        src_recd_id = params.get('src_recd_id')
        target_year = params['target_year']+ "-01-01"
        divident_threshhold = int(params['divident_threshhold'])
        target_worker = FilterDeamonFactory.get_Re_Filter_Deamon(StockFilterBasicDeamon._DIVIDEND_TYPE ,name_market,src_recd_id,target_year,0,divident_threshhold)
        if not target_worker.is_alive():
            target_worker.start()
        else:
            raise Exception('已经运行中,重复提交')
        rtnJson = {'AJAX_RESULT': True, 'WILLIAM_WORKER': target_worker.to_filter_worker_info_dict()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

#重新启动一个进行到一半的任务
def restart_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        name_market = '' #params['name_market']
        recd_id = params.get('recd_id')
        target_worker = FilterDeamonFactory.create_Filter_Deamon_By_id(recd_id)
        if not target_worker.is_alive():
            target_worker.start()
        else:
            raise Exception('已经运行中,重复提交')
        rtnJson = {'AJAX_RESULT': True, 'WORKER_INFO': target_worker.to_filter_worker_info_dict()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


def stop_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        rec_code = params['rec_code']
        from StockFilterApp.models import StockFilterRecordTbl
        target_rec = StockFilterRecordTbl.objects.get(id_record =rec_code )
        #executor.shutdown(wait=False, cancel_futures=True)
        target_workder = FilterDeamonFactory.get_Filter_Deamon_By_Id(target_rec.id_record)
        target_workder.task_pool.shutdown(wait=False, cancel_futures=True)
        import time
        time.sleep(5)
        while not target_workder.task_pool._work_queue.empty():
            target_workder.task_pool._work_queue.get()
        FilterDeamonFactory.clear_Filter_Deamon(rec_code)
        rtnJson = {'AJAX_RESULT': True, 'WORKER_INFO': target_workder.to_filter_worker_info_dict()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

def clear_worker_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl
        rec_code = int(params['rec_code'])
        # 先确认该任务 是不是另外一个任务的前序任务 如果是不能删除
        if StockFilterRecordTbl.objects.filter(src_record = rec_code).count()==0:
            StockFiltedDetailTbl.objects.filter(code_rec = rec_code).delete()
            StockFilterRecordTbl.objects.filter(id_record =rec_code).delete()
        else:
            up_rec = StockFilterRecordTbl.objects.filter(src_record = rec_code).first()
            raise Exception('[%d]编号的记录是[%d]的父任务'%(up_rec.id_record,rec_code))
        rtnJson = {'AJAX_RESULT': True, 'rec_code': rec_code}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)

