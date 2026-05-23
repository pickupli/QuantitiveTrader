from ast import Raise
from StockFilterApp.models import StockMetaInfo,StockFilterRecordTbl
import datetime
import akshare as ak

# 简单工厂类
class FilterDeamonFactory:
    Filter_Deamon_Dict = {}
    @staticmethod
    def get_Filter_Deamon(src_record,filter_type,market_name,end_day,day_span,threshhold_a,threshhold_b):
        recs = StockFilterRecordTbl.objects.filter(name_filter=filter_type,src_record = src_record,date_1_filter=end_day,param_a=day_span,param_b=threshhold_a,param_c=threshhold_b)
        if len(recs)==0:
            rec_info = StockFilterRecordTbl.objects.create(
                name_filter = filter_type,
                date_1_filter = end_day,
                date_2_filter = datetime.datetime.today(),
                src_record = src_record,
                param_a = day_span,
                param_b = threshhold_a,
                param_c = threshhold_b,
                param_d = 0,
                param_e = 0,
                param_f = 0,
                job_indicator = 0,
                submit_time = datetime.datetime.now(),
                accomplish_time = datetime.datetime.now()
            )
        else:
            rec_info = recs[0]
        if rec_info.job_indicator==1:
            raise Exception('已经有筛选结果!')
        f_deamon = FilterDeamonFactory.Filter_Deamon_Dict.get(rec_info.id_record) 
        if f_deamon is not None:
            return f_deamon
        end_date = datetime.datetime.strptime(end_day,'%Y-%m-%d')
        start_date = None
        from StockFilterApp.filter_factory.Filter_Vibration import StockVibrationRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_William import StockWilliamsRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_Divident import DividentRateFilterDeamon
        from StockFilterApp.filter_factory.Filter_KDJ import StockKDJRateFilterDeamon

        if filter_type == StockWilliamsRateFilterDeamon._WR_TYPE:
            newDeamon = StockWilliamsRateFilterDeamon(market_name,src_record,end_date,day_span,threshhold_a,threshhold_b)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == StockVibrationRateFilterDeamon._KDJ_TYPE:
            newDeamon = StockKDJRateFilterDeamon(market_name,src_record,end_date,day_span,threshhold_a,threshhold_b)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon

        elif filter_type == StockVibrationRateFilterDeamon._VIVRATION_TYPE:
            newDeamon = StockVibrationRateFilterDeamon(market_name,src_record,end_date,day_span,threshhold_a)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == StockVibrationRateFilterDeamon._DIVIDEND_TYPE:
            newDeamon = DividentRateFilterDeamon(market_name,src_record,end_date,day_span,threshhold_a)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        else:
            raise ValueError("Unknown Filter type")


    @staticmethod
    #根据ID 生成一个WORKER
    def create_Filter_Deamon_By_id(rec_id):
        rtn_worker = FilterDeamonFactory.get_Filter_Deamon_By_Id(rec_id) 
        if rtn_worker is not None:
            return rtn_worker

        recs = StockFilterRecordTbl.objects.filter(id_record=rec_id)
        if len(recs)==0:
            raise Exception('编号[%d]任务不存在' % rec_id)
        else:
            rec_info = recs[0]

        if rec_info.job_indicator==1:
            raise Exception('已经有筛选结果!')
        market_name = ''
        src_record,start_date,end_date,day_span,threshhold_a,threshhold_b = rec_info.src_record,rec_info.date_2_filter,rec_info.date_1_filter,rec_info.param_a,rec_info.param_b ,rec_info.param_c      
        filter_type = rec_info.name_filter
        from StockFilterApp.filter_factory.Filter_Vibration import StockVibrationRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_William import StockWilliamsRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_Divident import DividentRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_KDJ import StockKDJRateFilterDeamon

        if filter_type == StockWilliamsRateFilterDeamon._WR_TYPE:
            newDeamon = StockWilliamsRateFilterDeamon(market_name,src_record,end_date,day_span,threshhold_a,threshhold_b)  
            #            StockWilliamsRateFilterDeamon(market_name,rec_info.src_record,'',start_date,end_date,day_span,threshhold)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == StockVibrationRateFilterDeamon._KDJ_TYPE:
            newDeamon = StockKDJRateFilterDeamon(market_name,rec_info.src_record,end_date,day_span,threshhold_a,threshhold_b)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == StockVibrationRateFilterDeamon._VIVRATION_TYPE:
            newDeamon = StockVibrationRateFilterDeamon(market_name,rec_info.src_record,end_date,day_span,threshhold_a)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == DividentRateFilterDeamon._DIVIDEND_TYPE:
            divident_rate = rec_info.param_b
            newDeamon = DividentRateFilterDeamon(market_name,src_record,end_date,day_span,divident_rate)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        else:
            raise ValueError("Unknown Filter type")


    @staticmethod
    #在其他结果基础上筛选
    def get_Re_Filter_Deamon(filter_type,market_name,src_record,end_day,day_span,threshhold):

        ref_record = StockFilterRecordTbl.objects.filter(id_record = src_record).first()
        if ref_record is None:
            raise Exception("[%s]不存在" % src_record)

        new_filter_type = ref_record.name_filter +"&" +filter_type

        recs = StockFilterRecordTbl.objects.filter(name_filter=new_filter_type,date_1_filter=end_day,param_a=day_span,param_b=threshhold)
        if len(recs)==0:
            rec_info = StockFilterRecordTbl.objects.create(
                name_filter = new_filter_type,
                date_1_filter = end_day,
                date_2_filter = datetime.datetime.today(),
                param_a = day_span,
                param_b = threshhold,
                param_c = 0,
                param_d = 0,
                param_e = 0,
                param_f = 0,
                job_indicator = 0,
                submit_time = datetime.datetime.now(),
                accomplish_time = datetime.datetime.now()
            )
        else:
            rec_info = recs[0]

        if rec_info.job_indicator==1:
            raise Exception('已经有筛选结果!')
        f_deamon = FilterDeamonFactory.Filter_Deamon_Dict.get(rec_info.id_record) 
        if f_deamon is not None:
            return f_deamon
        end_date = datetime.datetime.strptime(end_day,'%Y-%m-%d')

        start_date,end_date = FilterDeamonFactory.get_last_trade_day_span(end_date,day_span)        

        from StockFilterApp.filter_factory.Filter_Vibration import StockVibrationRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_William import StockWilliamsRateFilterDeamon 
        from StockFilterApp.filter_factory.Filter_Divident import DividentRateFilterDeamon 

        if filter_type == StockWilliamsRateFilterDeamon._WR_TYPE:
            newDeamon = StockWilliamsRateFilterDeamon(market_name,start_date,end_date,day_span,threshhold)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == StockVibrationRateFilterDeamon._VIVRATION_TYPE:
            newDeamon = StockVibrationRateFilterDeamon(market_name,start_date,end_date,day_span,threshhold)
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        elif filter_type == DividentRateFilterDeamon._DIVIDEND_TYPE:
            newDeamon = DividentRateFilterDeamon(market_name,src_record,end_day,threshhold) 
            FilterDeamonFactory.Filter_Deamon_Dict[rec_info.id_record] = newDeamon
            return newDeamon
        else:
            raise ValueError("Unknown Filter type")



    @staticmethod
    def get_Filter_Deamon_By_Id(rec_id):
        return  FilterDeamonFactory.Filter_Deamon_Dict.get(rec_id) 



    @staticmethod
    def clear_Filter_Deamon(rec_id):
        target_deamon = FilterDeamonFactory.Filter_Deamon_Dict.get(rec_id)
        if target_deamon is not None:
            target_deamon.clear_filter_worker_pool()
        return  FilterDeamonFactory.Filter_Deamon_Dict.pop(rec_id) 
