from django.http import JsonResponse
import datetime 
from StockFilterApp.models import StockSZHisTransactionDailyTbl,StockSHHisTransactionDailyTbl,StockMetaInfo
from StockFilterApp.views_decorator.ajax_wrapper import portal_check


# 读取深圳和上海市场的涨幅头几位列表
def get_top_stock_list_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):

        date_str = params['target_date']
        target_date = datetime.datetime.strptime(date_str,'%Y-%m-%d')
        daydiff = datetime.timedelta(days=1)   
        sh_his_list =[]
        while len(sh_his_list)==0:
            date_str = target_date.strftime('%Y-%m-%d')
            recs = StockSHHisTransactionDailyTbl.objects.filter(date_trans=date_str).order_by('-diff_rate')[0:5]
            for buf_trans in recs:
                buf_rec = buf_trans.to_sh_his_dict()
                meta_info = StockMetaInfo.objects.get(code_stock=buf_rec['code_stock']).to_stock_meta_dict()
                buf_rec['META_INFO']=meta_info
                sh_his_list.append(buf_rec) 
            if len(sh_his_list)==0:
                target_date = target_date- daydiff

        sz_his_list =[]
        while len(sz_his_list)==0:
            date_str = target_date.strftime('%Y-%m-%d')
            recs = StockSZHisTransactionDailyTbl.objects.filter(date_trans=date_str).order_by('-diff_rate')[0:5]
            for buf_trans in recs:
                buf_rec = buf_trans.to_sz_his_dict()
                meta_info = StockMetaInfo.objects.get(code_stock=buf_rec['code_stock']).to_stock_meta_dict()
                buf_rec['META_INFO']=meta_info
                sz_his_list.append(buf_rec) 
            if len(sz_his_list)==0:
                target_date = target_date- daydiff
        target_date_str = target_date.strftime('%Y-%m-%d')

        rtnJson = {'AJAX_RESULT': True, 'SH_TRANS_LIST': sh_his_list ,'SZ_TRANS_LIST':sz_his_list,'Target_Date_Str':target_date_str }
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


def get_last_work_day():
    daydiff = datetime.timedelta(days=1)   
    targetDay= datetime.date.today()
    while not targetDay.isoweekday():
        targetDay= targetDay-daydiff
    return targetDay
