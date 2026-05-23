
#一个单独股票的处理流程
from datetime import datetime
from StockFilterApp.models import StockMetaInfo,StockSHHisTransactionDailyTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyTbl,StockSZHisTransactionDailyHfqTbl
from StockFilterApp.refresher.SingleStockWorker.TransHisDailyWorker import TransHisDailyWorker
from StockFilterApp.refresher.SingleStockWorker.KDJWorker import KDJWorker
from StockFilterApp.refresher.SingleStockWorker.MACDWorker import MacdWorker
from StockFilterApp.refresher.SingleStockWorker.RSIWorker import RSIWorker
from StockFilterApp.refresher.SingleStockWorker.BOLLWorker import BOLLWorker
from StockFilterApp.refresher.SingleStockWorker.BIASWorker import BIASWorker
from StockFilterApp.refresher.SingleStockWorker.VRWorker import VRWorker
from StockFilterApp.refresher.SingleStockWorker.OBVWorker import OBVWorker
from StockFilterApp.refresher.SingleStockWorker.CCIWorker import CCIWorker
from StockFilterApp.refresher.SingleStockWorker.ROCWorker import ROCWorker


from StockFilterApp.util import rabbit_deamon
import traceback

# 计算更新每天的 交易记录 以及和每日交易记录相关的各种KDJ  MACD 数据
class StockDailyRefreshWorker():
    def __init__(self,code_stock) -> None:
        self.code_stock = code_stock
        target_stock_info  = StockMetaInfo.objects.filter(code_stock=code_stock ).filter().first() # ,code_stock ='600653'
        if target_stock_info is None:
            raise Exception('[%s]为编号的个股不存在' % code_stock)
        self.name_stock = target_stock_info.name_stock
        self.name_market = target_stock_info.market_stock

    def process_daily_refresh(self):
        # self,code_stock,name_stock,name_market,queue_name,target_market_tbl,hfq_tag
        try:
            target_his_table = StockSHHisTransactionDailyTbl
            target_hfq_his_table = StockSHHisTransactionDailyHfqTbl
            self.queue_name = rabbit_deamon.Sh_Trans_Log_Que
            if self.name_market == '深交所':
                target_his_table = StockSZHisTransactionDailyTbl
                target_hfq_his_table = StockSZHisTransactionDailyHfqTbl
                self.queue_name = rabbit_deamon.Sz_Trans_Log_Que
            his_trans_recorder = TransHisDailyWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name,target_his_table,False)
            his_trans_recorder.process_refresh()
            self.queue_name = rabbit_deamon.Sh_Trans_Hfq_Log_Que
            if self.name_market == '深交所':
                self.queue_name = rabbit_deamon.Sz_Trans_Hfq_Log_Que

            start_t = datetime.now()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt=f'-------------------------------准备处理[{self.code_stock}]-({self.name_stock})')                    
            his_hfq_trans_recorder = TransHisDailyWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name,target_hfq_his_table,True)
            his_hfq_trans_recorder.process_refresh()
            kdj_worker = KDJWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            kdj_worker.process_refresh()
            macd_worker = MacdWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            macd_worker.process_refresh()           
            rsi_worker = RSIWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            rsi_worker.process_refresh()
            bias_worker = BIASWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            bias_worker.process_refresh()
            boll_worker = BOLLWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            boll_worker.process_refresh()

            vr_worker = VRWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            vr_worker.process_refresh()
            obv_worker = OBVWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            obv_worker.process_refresh()
            cci_worker = CCIWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            cci_worker.process_refresh()
            roc_worker = ROCWorker(self.code_stock,self.name_stock,self.name_market,self.queue_name)
            roc_worker.process_refresh()

            end_t = datetime.now()
            t_span = end_t - start_t
            t_lag_str =f"{int(t_span.seconds/60)}:{int(t_span.seconds%60)}.{int(t_span.microseconds / 10000)}"
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt=f'————————————————————————————————【{t_lag_str}】结束[{self.code_stock}]-({self.name_stock})')                    
             
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='处理个股[%s]交易记录出错-[%s]' % (self.code_stock,err_str))        
