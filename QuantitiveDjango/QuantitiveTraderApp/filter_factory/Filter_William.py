from time import time
import traceback
import akshare as ak
from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyHfqTbl
import datetime
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
import pandas as pd
from concurrent.futures import ThreadPoolExecutor,as_completed,wait,ALL_COMPLETED 

class StockWilliamsRateFilterDeamon(StockFilterBasicDeamon):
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
        self.task_pool=ThreadPoolExecutor(1)

        recs = StockFilterRecordTbl.objects.filter(name_filter=self._WR_TYPE,src_record=self.src_record_id,date_1_filter=self.end_date,param_a=day_span,param_b = threshhold_a,param_c=threshhold_b)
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
    

    # 计算威廉指数
    def calculate_rate(self,params):
        try:
            code_stock,name_stock,name_market,target_day,day_span,threshhold = params
            start_str = self.start_date.strftime('%Y-%m-%d')
            end_str = self.end_date.strftime('%Y-%m-%d')
            retry_tag = True
            if StockFiltedDetailTbl.objects.filter(code_rec=self.record_code,code_stock=code_stock).count()==0:
                while retry_tag:
                    try:
                        his_table = StockSZHisTransactionDailyHfqTbl
                        if name_market=='上交所':
                            his_table = StockSHHisTransactionDailyHfqTbl
                        queryset = his_table.objects.filter(code_stock=code_stock,date_trans__gte=start_str,date_trans__lte=end_str).order_by('-date_trans')
                        data = list(queryset.values())
                        stock_zh_a_hist_df = pd.DataFrame.from_dict(data)
                        #print(stock_zh_a_hist_df.head(10))
                        '''
                        code_stock = models.CharField(max_length=100, db_comment='交易代码')
                        date_trans = models.DateField(db_comment='日期')
                        start_with = models.IntegerField(db_comment='开盘价 。2位小数')
                        end_with = models.IntegerField(db_comment='收盘价。2位小数')
                        top_price = models.IntegerField(db_comment='当日最高价。2位小数')
                        bottom_price = models.IntegerField(db_comment='当日最低价。2位小数')
                        deal_volume = models.BigIntegerField(db_comment='成交量')
                        deal_sum = models.BigIntegerField(db_comment='成交金额。')
                        vibration_rate = models.IntegerField(db_comment='振幅.2位小数')
                        diff_rate = models.IntegerField(db_comment='涨跌幅.2位小数')
                        diff_amount = models.IntegerField(db_comment='涨跌额,2位小数')
                        exchange_rate = models.IntegerField(db_comment='换手率,2位小数')                        
                        '''
                        if stock_zh_a_hist_df.shape[0]>0:
                            price_max = stock_zh_a_hist_df['top_price'].max()
                            price_min = stock_zh_a_hist_df['bottom_price'].min()
                            close_price = stock_zh_a_hist_df.head(1)['end_with'].values[0]
                            williamRate = (price_max-close_price)*10000/(price_max-price_min)
                        else:
                            return (code_stock,"【%s】 %s-%s日 无数据!" % (name_stock,start_str,end_str),-1,True)                
                        retry_tag = False
                    except Exception as e1:
                        traceback.print_exc()
                        import random
                        import time
                        time.sleep(random.random()*10)         
            else:
                return (code_stock,"ALREADY DONE" % (name_stock,end_str),-1,False)                
            return code_stock,name_stock,williamRate,True
        except Exception as e:
            return ('',e.__str__(),-1,False)
    def worker_done(self,result):
        #rec = StockFilterRecordTbl.objects.get(name_filter=StockFilterFactory._WR_TYPE,date_1_filter=self.end_day,param_a=self.day_span,param_b = self.threshhold)      
        try:          
            code_stock,name_stock,result_a, record_switch=result
            if  int(result[2])>=int(self.threshhold_a*100) and int(result[2])<=int(self.threshhold_b*100):
                tag = True
                is_retry = False
                while tag:
                    try:
                        sql_result = StockFiltedDetailTbl.objects.create(
                            code_rec = self.record_code,
                            code_stock = result[0],
                            name_stock = result[1],
                            result_a = int(result[2]),
                            result_b = 0,
                            result_c = 0,
                            result_d = 0,
                            is_qualified = 1 if result_a > 0 else 0 ,
                            rec_time = datetime.datetime.now()
                        )
                        tag = False
                    except Exception as e:   
                        import time,traceback,random
                        traceback.print_exc()
                        time.sleep(int(random.random()*10))
            else:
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