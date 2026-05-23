from tkinter.messagebox import NO
from django.http import JsonResponse
from StockFilterApp.views_decorator.ajax_wrapper import portal_check,wrap_pager
from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl
from StockFilterApp.filter_factory.Filter_William import StockWilliamsRateFilterDeamon
from StockFilterApp.filter_factory.Filter_Vibration import StockVibrationRateFilterDeamon
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
from StockFilterApp.filter_factory.FilterDeamonFactory import FilterDeamonFactory


# 读取已经计算完成的威廉指数结果
def get_record_info_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        target_id = int(params['target_id'])
        result_count = StockFiltedDetailTbl.objects.filter(code_rec=target_id,is_qualified=1).count() #  
        target_rec = StockFilterRecordTbl.objects.get(id_record = target_id)
        rec_info_dict = target_rec.to_filter_record_dict()
        rec_info_dict.update({'detail_count':result_count})
        rtnJson = {'AJAX_RESULT': True, 'RECORD_INFO':rec_info_dict}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)    