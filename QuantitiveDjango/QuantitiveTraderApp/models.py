from email.policy import default
from tokenize import Comment
from django.db import models
from django.contrib.auth.models import AbstractUser

class StockMetaInfo(models.Model):
    id_stock = models.AutoField(primary_key=True, db_comment='系统编号')
    name_stock = models.CharField(max_length=100, db_comment='股票名称')
    code_stock = models.CharField(max_length=100, db_comment='交易代码')
    market_stock = models.CharField(max_length=100, db_comment='交易市场')
    market_sector_stock = models.CharField(max_length=100, db_comment='交易板块')
    total_market_value = models.BigIntegerField(db_comment='总市值')
    total_circulation_value = models.BigIntegerField(db_comment='流通市值')
    sector_stock = models.CharField(max_length=100, db_comment='行业')
    ipo_date = models.DateField(db_comment='上市时间')
    total_volume_stock = models.BigIntegerField(db_comment='总股本')
    total_circulation_stock = models.BigIntegerField(db_comment='流通股')
    is_integrated = models.SmallIntegerField(db_comment='数据是否完备')
    time_check = models.DateTimeField(db_comment='上次检查数据完整性时间')
    modify_time = models.DateTimeField(db_column='Modify_Time', db_comment='跟新时间')  # Field name made lowercase.
    class Meta:
        managed = False
        db_table = 'stock_meta_info'
    def to_stock_meta_dict(self):
        his_dict = {
            'id_stock': self.id_stock,
            'name_stock': self.name_stock,
            'code_stock': self.code_stock,
            'market_stock': self.market_stock,
            'market_sector_stock': self.market_sector_stock,
            'total_market_value': self.total_market_value,
            'total_circulation_value': self.total_circulation_value,
            'sector_stock': self.sector_stock,
            'ipo_date': self.ipo_date,
            'total_volume_stock': self.total_volume_stock,
            'total_circulation_stock': self.total_circulation_stock,
            'is_integrated':self.is_integrated,
            'time_check':self.time_check.strftime('%Y-%m-%D'),
            'modify_time': self.modify_time.strftime('%Y-%m-%D'),
        }
        return his_dict


# 个股日交易记录
class StockSHHisTransactionDailyTbl(models.Model):
    id_trans = models.AutoField(primary_key=True, db_comment='系统编号')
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

    class Meta:
        managed = False
        db_table = 'stock_sh_his_transaction_daily'
        unique_together = (('code_stock', 'date_trans'),)

class StockSHHisTransactionDailyHfqTbl(models.Model):
    id_trans = models.AutoField(primary_key=True, db_comment='系统编号')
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

    class Meta:
        managed = False
        db_table = 'stock_sh_his_transaction_hfq_daily'
        unique_together = (('code_stock', 'date_trans'),)


# 个股日交易记录
class StockSZHisTransactionDailyTbl(models.Model):
    id_trans = models.AutoField(primary_key=True, db_comment='系统编号')
    code_stock = models.CharField(max_length=100, db_comment='交易代码')
    date_trans = models.DateField(db_comment='日期')
    start_with = models.IntegerField(db_comment='开盘价 。2位小数',default=0)
    end_with = models.IntegerField(db_comment='收盘价。2位小数',default=0)
    top_price = models.IntegerField(db_comment='当日最高价。2位小数',default=0)
    bottom_price = models.IntegerField(db_comment='当日最低价。2位小数',default=0)
    deal_volume = models.BigIntegerField(db_comment='成交量',default=0)
    deal_sum = models.BigIntegerField(db_comment='成交金额。',default=0)
    vibration_rate = models.IntegerField(db_comment='振幅.2位小数',default=0)
    diff_rate = models.IntegerField(db_comment='涨跌幅.2位小数',default=0)
    diff_amount = models.IntegerField(db_comment='涨跌额,2位小数',default=0)
    exchange_rate = models.IntegerField(db_comment='换手率,2位小数',default=0)

    class Meta:
        managed = False
        db_table = 'stock_sz_his_transaction_daily'
        unique_together = (('code_stock', 'date_trans'),)
    def to_sh_his_dict(self):
        his_dict = {
            'id_trans': self.id_trans,
            'code_stock': self.code_stock,
            'date_trans': self.date_trans,
            'start_with': self.start_with,
            'end_with': self.end_with,
            'top_price': self.top_price,
            'bottom_price': self.bottom_price,
            'deal_volume': self.deal_volume,
            'deal_sum': self.deal_sum,
            'vibration_rate': self.vibration_rate,
            'diff_rate': self.diff_rate,
            'diff_amount': self.diff_amount,
            'exchange_rate': self.exchange_rate,
        }
        return his_dict

# 个股日交易记录
class StockSZHisTransactionDailyHfqTbl(models.Model):
    id_trans = models.AutoField(primary_key=True, db_comment='系统编号')
    code_stock = models.CharField(max_length=100, db_comment='交易代码')
    date_trans = models.DateField(db_comment='日期')
    start_with = models.IntegerField(db_comment='开盘价 。2位小数',default=0)
    end_with = models.IntegerField(db_comment='收盘价。2位小数',default=0)
    top_price = models.IntegerField(db_comment='当日最高价。2位小数',default=0)
    bottom_price = models.IntegerField(db_comment='当日最低价。2位小数',default=0)
    deal_volume = models.BigIntegerField(db_comment='成交量',default=0)
    deal_sum = models.BigIntegerField(db_comment='成交金额。',default=0)
    vibration_rate = models.IntegerField(db_comment='振幅.2位小数',default=0)
    diff_rate = models.IntegerField(db_comment='涨跌幅.2位小数',default=0)
    diff_amount = models.IntegerField(db_comment='涨跌额,2位小数',default=0)
    exchange_rate = models.IntegerField(db_comment='换手率,2位小数',default=0)

    class Meta:
        managed = False                    
        db_table = 'stock_sz_his_transaction_hfq_daily'
        unique_together = (('code_stock', 'date_trans'),)
    def to_sh_his_dict(self):
        his_dict = {
            'id_trans': self.id_trans,
            'code_stock': self.code_stock,
            'date_trans': self.date_trans,
            'start_with': self.start_with,
            'end_with': self.end_with,
            'top_price': self.top_price,
            'bottom_price': self.bottom_price,
            'deal_volume': self.deal_volume,
            'deal_sum': self.deal_sum,
            'vibration_rate': self.vibration_rate,
            'diff_rate': self.diff_rate,
            'diff_amount': self.diff_amount,
            'exchange_rate': self.exchange_rate,
        }
        return his_dict



class StockFilterRecordTbl(models.Model):
    id_record = models.BigAutoField(primary_key=True)
    name_filter = models.CharField(max_length=100, db_collation='utf8mb4_0900_ai_ci')
    src_record = models.BigIntegerField(db_comment='来源结果集',default=0)
    date_1_filter = models.DateField(db_comment='第一个日期参数')
    date_2_filter = models.DateField(db_comment='第二个日期参数')
    param_a = models.BigIntegerField()
    param_b = models.BigIntegerField()
    param_c = models.BigIntegerField()
    param_d = models.BigIntegerField()
    param_e = models.BigIntegerField()
    param_f = models.BigIntegerField()
    job_indicator = models.IntegerField(default=0)    
    submit_time = models.DateTimeField()
    accomplish_time = models.DateTimeField()
    class Meta:
        managed = False
        db_table = 'stock_filter_record_tbl'
    def get_up_record_desc(self):
        up_content = ''
        if self.src_record>0:
            up_record = StockFilterRecordTbl.objects.get(id_record= self.src_record)
            up_content = up_record.get_record_desc()+'<br/>'+ up_record.get_up_record_desc()
            if up_record.src_record>0:
                up_content = up_record.get_record_desc()+'<br/>'+ up_record.get_up_record_desc()
            else:
                up_content = up_record.get_record_desc()
        return up_content
    def get_record_desc(self):
        from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
        name_filter = StockFilterBasicDeamon.Filter_Name_Map[self.name_filter]
        description_filter = ''
        if self.name_filter == StockFilterBasicDeamon._WR_TYPE:
            description_filter  = '【%s】 截至日:(%s) 跨度(%d)日,阈值下限(%d),阈值上限(%d)' %(name_filter,self.date_1_filter.strftime('%Y-%m-%d'),self.param_a,self.param_b,self.param_c)
        elif self.name_filter == StockFilterBasicDeamon._VIVRATION_TYPE:
            description_filter  = '【%s】截至日:(%s) 跨度(%d)日,阈值(%d)' %(name_filter,self.date_1_filter.strftime('%Y-%m-%d'),self.param_a,self.param_b)
        elif self.name_filter == StockFilterBasicDeamon._DIVIDEND_TYPE:
            description_filter  = '【%s】目标年度:(%s) 分红率门槛(%d)' %(name_filter,self.date_1_filter.strftime('%Y'),self.param_a)
        return description_filter
    def to_filter_record_dict(self):
        # 计算以及筛选好的数据
        detail_count = StockFiltedDetailTbl.objects.filter(code_rec=self.id_record).count()
        detail_count_qualified = StockFiltedDetailTbl.objects.filter(code_rec=self.id_record,is_qualified=1).count()
        detail_count_n_qualified = detail_count- detail_count_qualified
        content_src_record = ''            
        rec_dict = {
            'id_record': self.id_record,
            'name_filter': self.name_filter,
            'src_record':self.src_record,
            'date_1_filter': self.date_1_filter.strftime('%Y-%m-%d'),
            'date_2_filter': self.date_2_filter.strftime('%Y-%m-%d'),
            'param_a': self.param_a,
            'param_b': self.param_b,
            'param_c': self.param_c,
            'param_d': self.param_d,
            'param_e': self.param_e,
            'param_f': self.param_f,
            'job_indicator': self.job_indicator,
            'submit_time': self.submit_time.strftime('%Y-%m-%d %H:%M:%S'),
            'accomplish_time': self.accomplish_time.strftime('%Y-%m-%d %H:%M:%S'),
            'detail_count':detail_count,
            'detail_count_qualified':detail_count_qualified,
            'detail_count_n_qualified':detail_count_n_qualified,
            'desc_filter':self.get_record_desc(),
            'up_desc_filter':self.get_up_record_desc()
        }
        if self.src_record!=0:
            src_dict = StockFilterRecordTbl.objects.get(id_record = self.src_record).to_filter_record_dict()
            rec_dict.update({'src_record':src_dict})
        else:
            rec_dict.update({'src_record':0})

        return rec_dict

class StockFiltedDetailTbl(models.Model):
    id_detail = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    name_stock = models.CharField(max_length=100)
    is_qualified = models.IntegerField()
    code_rec = models.BigIntegerField(blank=True, null=True)
    result_a = models.BigIntegerField(blank=True, null=True)
    result_b = models.BigIntegerField(blank=True, null=True)
    result_c = models.BigIntegerField(blank=True, null=True)
    result_d = models.BigIntegerField(blank=True, null=True)
    rec_time = models.DateTimeField()
    class Meta:
        managed = False
        db_table = 'stock_filted_detail_tbl'
    def to_filted_detail_dict(self):
        detail_dict = {
            'id_detail': self.id_detail,
            'code_stock': self.code_stock,
            'name_stock': self.name_stock,
            'is_qualified': self.is_qualified,
            'code_rec': self.code_rec,
            'result_a': self.result_a,
            'result_b': self.result_b,
            'result_c': self.result_c,
            'result_d': self.result_d,
            'rec_time': self.rec_time.strftime('%Y-%m-%d %H:%M:%S'),
        }
        return detail_dict


'''
报告期      业绩披露日期         送转股份-送转总比例  送转股份-送股比例  送转股份-转股比例  现金分红-现金分红比例  现金分红-现金分红比例描述                  现金分红-股息率   每股收益     每股净资产     每股公积金   每股未分配利润   净利润同比增长        总股本       预案公告日       股权登记日       除权除息日  方案进度      最新公告日期

1997-12-31  1998-04-24         6.5                 1.5              5.0              1.00                  10送1.50转5.00派1.00元(含税,扣税后0.50元)  0.006101        NaN          3.940000      2.125570    0.579750        90.132384          90080000      NaT             1998-04-29      1998-04-30  实施分配      1998-04-24
1998-12-31  1999-06-15         0.0                 0.0              0.0              1.00                  10派1.00元(含税,扣税后0.80元)              0.007199        0.270        2.500000      0.985194    0.238184        9.057312           148632000     NaT             1999-06-18      1999-06-21  实施分配      1999-06-15
'''

class StockDividendHisTbl(models.Model):
    id_dvdd_his = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    name_stock = models.CharField(max_length=100)
    is_qualified = models.IntegerField()
    report_period = models.DateTimeField(blank=True, null=True, db_comment='报告期')
    dispose_date = models.DateTimeField(blank=True, null=True, db_comment='业绩披露日期')
    bonus_convert_share_total_rate = models.IntegerField(blank=True, null=True, db_comment='送转股份-总比例*100')
    bonus_share_rate = models.IntegerField(blank=True, null=True, db_comment='送转股份-送股比例*100')
    converted_share_rate = models.IntegerField(blank=True, null=True, db_comment='送转股份-转股比例*100')
    bonus_cash_rate = models.IntegerField(blank=True, null=True, db_comment='现金分红-现金分红比例*100')
    bonus_cash_desc = models.CharField(max_length=200, blank=True, null=True, db_comment='现金分红-现金分红比例描述')
    bonus_cash_dividend_rate = models.IntegerField(blank=True, null=True, db_comment='现金分红-股息率')
    bonus_cash_pershare = models.IntegerField(blank=True, null=True, db_comment='每股收益(分)')
    book_value_pershare = models.IntegerField(blank=True, null=True, db_comment='每股净资产(分)')
    capital_reserve_pershare = models.IntegerField(blank=True, null=True, db_comment='每股公积金(分)')
    retained_earnings_pershare = models.IntegerField(blank=True, null=True, db_comment='每股未分配利润(分)')
    yearonyear_growth_in_netprofit = models.IntegerField(blank=True, null=True, db_comment='净利润同比增长')
    total_share_capital = models.BigIntegerField(blank=True, null=True, db_comment='总股本')
    date_of_record = models.DateTimeField(blank=True, null=True, db_comment='股权登记日')
    exdividend_date = models.DateTimeField(blank=True, null=True, db_comment='除权除息日')
    rec_time = models.DateTimeField(blank=True, null=True, db_comment='记录时刻')

    class Meta:
        managed = False
        db_table = 'stock_dividend_his_tbl'


#KDJ数据记录
class StockRateKdjTbl(models.Model):
    id_kdj = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    span_kdj = models.IntegerField()
    rsv_kdj = models.BigIntegerField()
    k_val = models.BigIntegerField()
    d_val = models.BigIntegerField()
    j_val = models.BigIntegerField()
    class Meta:
        managed = False
        db_table = 'stock_rate_kdj_tbl'

class StockRateMacdTbl(models.Model):
    id_macd = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    span_macd = models.IntegerField()
    sma_12 = models.BigIntegerField()
    sma_26 = models.BigIntegerField()
    ema_12 = models.BigIntegerField()
    ema_26 = models.BigIntegerField()
    dif_val = models.BigIntegerField()
    dea_val = models.BigIntegerField()
    bar_macd = models.BigIntegerField()

    class Meta:
        managed = False
        db_table = 'stock_rate_macd_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateRsiTbl(models.Model):
    id_rsi = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    avg_gain_6 = models.BigIntegerField(default=0)
    avg_gain_12 = models.BigIntegerField(default=0)
    avg_gain_24 = models.BigIntegerField(default=0)
    avg_loss_6 = models.BigIntegerField(default=0)
    avg_loss_12 = models.BigIntegerField(default=0)
    avg_loss_24 = models.BigIntegerField(default=0)
    rsi_6_val = models.BigIntegerField(default=0)
    rsi_12_val = models.BigIntegerField(default=0)
    rsi_24_val = models.BigIntegerField(default=0)
    class Meta:
        managed = False
        db_table = 'stock_rate_rsi_tbl'
        unique_together = (('code_stock', 'date_cal'))

class StockRateBollTbl(models.Model):
    id_boll = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    span_boll = models.IntegerField()
    mid_val = models.BigIntegerField()
    upper_val = models.BigIntegerField()
    lower_val = models.BigIntegerField()

    class Meta:
        managed = False
        db_table = 'stock_rate_boll_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateAsiTbl(models.Model):
    id_asi = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    span_asi = models.IntegerField()
    asi_val = models.BigIntegerField()
    asit_val = models.BigIntegerField()

    class Meta:
        managed = False
        db_table = 'stock_rate_asi_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateBiasTbl(models.Model):
    id_bias = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    bias_6_val = models.IntegerField(default=0)
    bias_12_val = models.IntegerField(default=0)
    bias_24_val = models.IntegerField(default=0)

    class Meta:
        managed = False
        db_table = 'stock_rate_bias_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateVrTbl(models.Model):
    id_vr = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    vr_24_val = models.IntegerField(default=0)
    vr_26_val = models.IntegerField(default=0)
    class Meta:
        managed = False
        db_table = 'stock_rate_vr_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateObvTbl(models.Model):
    id_obv = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    obv_val = models.IntegerField(default=0)
    maobv_val = models.IntegerField(default=0)
    class Meta:
        managed = False
        db_table = 'stock_rate_obv_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateCciTbl(models.Model):
    id_cci = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    cci_10_val = models.IntegerField(default=0)
    cci_14_val = models.IntegerField(default=0)
    cci_20_val = models.IntegerField(default=0)
    cci_50_val = models.IntegerField(default=0)
    cci_100_val = models.IntegerField(default=0)
    class Meta:
        managed = False
        db_table = 'stock_rate_cci_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateRocTbl(models.Model):
    id_cci = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    roc_6_val = models.IntegerField(default=0)
    ma_3_roc_6_val = models.IntegerField(default=0)
    roc_12_val = models.IntegerField(default=0)
    ma_6_roc_12_val = models.IntegerField(default=0)
    roc_25_val = models.IntegerField(default=0)
    ma_12_roc_25_val = models.IntegerField(default=0)
    class Meta:
        managed = False
        db_table = 'stock_rate_roc_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class StockRateDmiTbl(models.Model):
    id_dmi = models.BigAutoField(primary_key=True)
    code_stock = models.CharField(max_length=100)
    date_cal = models.DateField()
    pdi_val = models.IntegerField(default=0)
    mdi_val = models.IntegerField(default=0)
    adx_val = models.IntegerField(default=0)
    adxr_val = models.IntegerField(default=0)

    class Meta:
        managed = False
        db_table = 'stock_rate_dmi_tbl'
        unique_together = (('code_stock', 'date_cal'),)

class TradeDayTbl(models.Model):
    id_trade_day = models.IntegerField(primary_key=True)
    trade_date = models.DateField()
    class Meta:
        managed = False
        db_table = 'trade_day_tbl'

class ShareUserMdl(AbstractUser):
    class Meta:
        managed = False
        db_table = 'stock_filter_user_tbl'
    def to_base_user_dict(self):
        date_joined_str = ''
        if self.date_joined is not None:
            date_joined_str = self.date_joined.strftime('%Y-%m-%d')
        last_login_str = ''
        if self.last_login is not None:
            last_login_str = self.last_login.strftime('%Y-%m-%d %H:%M:%S')
        user_dict = {
            'id': self.id,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'is_staff': self.is_staff,
            'is_active': self.is_active,
            'is_superuser': self.is_superuser,
            'date_joined': date_joined_str,
            'last_login': last_login_str,
        }
        return user_dict
