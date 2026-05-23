from time import time
import traceback
import akshare as ak
from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyHfqTbl,StockRateKdjTbl
import datetime
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
import pandas as pd
from concurrent.futures import ThreadPoolExecutor,as_completed,wait,ALL_COMPLETED 

class StockKDJRateFilterDeamon(StockFilterBasicDeamon):
    # 所有的日期变量 day 结束是字符串 date结束是datetime 类型
    def __init__(self,market_name,src_record,end_date,day_span,threshhold_a,threshhold_b):        
        super().__init__()
        self.src_record_id = src_record
        self.FILTER_TYPE = self._WR_TYPE
        self.market_name =market_name
        self.threshhold_a =threshhold_a
        self.threshhold_b =threshhold_b  
        self.indicator = False
        self.end_date = end_date
        self.task_pool=ThreadPoolExecutor(5)

        recs = StockFilterRecordTbl.objects.filter(name_filter=self._KDJ_TYPE,src_record=self.src_record_id,date_1_filter=self.end_date,param_a=day_span,param_b = threshhold_a,param_c=threshhold_b)
        self.start_date,self.end_date = self.get_last_trade_day_span(end_date, day_span)    
        if len(recs)==0:
            raise Exception('无记录.不能生成任务')
        else:
            pool_rec = recs[0]
            self.record_code = pool_rec.id_record                  
            if pool_rec.job_indicator == 0: # 说明上次有任务执行到一半 服务器停机
                wr_pool = self.get_filter_worker_pool()                          
                if wr_pool==None:
                    self.set_filter_worker_pool(self.task_pool)
                else:
                    self.task_pool = wr_pool
            else:
                raise Exception('数据已经计算完毕 请从结果中查找!')
    # 计算KDJ指数
    def calculate_rate(self,params):
        try:
            code_stock,name_stock,name_market,target_day,day_span,threshhold = params
            start_str = self.start_date.strftime('%Y-%m-%d')
            end_str = self.end_date.strftime('%Y-%m-%d')
            if StockFiltedDetailTbl.objects.filter(code_rec=self.record_code,code_stock=code_stock).count()==0:
                try:
                    queryset = StockRateKdjTbl.objects.filter(code_stock=code_stock,date_cal=target_day).first()
                    valid_t = ()
                    if queryset is not None:
                        if queryset.d_val>self.threshhold_a*10000  and queryset.d_val<self.threshhold_b*10000  :
                            return (code_stock,name_stock,queryset.k_val,queryset.d_val,queryset.j_val,True)                
                        else:
                            return (code_stock,"[%s]-[%f]" % (name_stock,queryset.d_val),-1,0,0,True)
                    else:
                        return (code_stock,"[%s]-[%s]" % (name_stock,'无数据'),-1,0,0,True)
                except Exception as e1:
                    return code_stock,e1,-1,0,0,False
            else:
                return (code_stock,"ALREADY DONE" % (name_stock,end_str),-1,0,0,False)                
        except Exception as e:
            return ('',e.__str__(),-1,0,0,False)
    def worker_done(self,result):
        #rec = StockFilterRecordTbl.objects.get(name_filter=StockFilterFactory._WR_TYPE,date_1_filter=self.end_day,param_a=self.day_span,param_b = self.threshhold)      
        try:          
            code_stock,name_stock,result_k,result_d,result_j, record_switch=result
            if  record_switch:
                try:
                    sql_result = StockFiltedDetailTbl.objects.create(
                        code_rec = self.record_code,
                        code_stock = result[0],
                        name_stock = result[1],
                        result_a = int(result_k),
                        result_b = int(result_d),
                        result_c = int(result_j),
                        result_d = 0,
                        is_qualified = 1 if result_d > 0 else 0 ,
                        rec_time = datetime.datetime.now()
                    )
                except Exception as e:   
                    import time,traceback,random
                    traceback.print_exc()
            else:
                print('CODE:[%s][%s]:%f' % (code_stock,name_stock,result_d)) 
                pass
        except Exception as e1:
            import time,traceback,random
            traceback.print_exc()
    def job_done(self):
        rec = StockFilterRecordTbl.objects.get(id_record = self.record_code)
        rec.job_indicator = 1
        rec.accomplish_time = datetime.datetime.now()
        rec.save()
        self.clear_filter_worker_pool()
        self.clear_filter_deamon()

    def record_qualified_detail(self):
        pass