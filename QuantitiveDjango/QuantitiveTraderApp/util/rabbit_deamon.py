import _thread
import traceback
import pika
import json
import logging
from django.conf import settings
from functools import partial


Trans_sh_His_Job_Que = 'trans_his_sh_job_Que'
Trans_sh_hfq_His_Job_Que = 'trans_his_sh_hfq_job_Que'
Trans_sz_His_Job_Que = 'trans_sz_his_job_Que'
Trans_sz_hfq_His_Job_Que = 'trans_sz_hfq_his_job_Que'
His_Dividend_Job_Que = 'his_Dividend_job_Que'
His_KDJ_Job_Que = 'his_KDJ_job_Que'
His_MACD_Job_Que = 'his_MACD_job_Que'
Meta_Info_Job_Que = 'Meta_Info_job_Que'
Stock_Integrity_Check_Job_Que = 'Stock_Integrity_Check_Job_Que'

JOB_MSG_QUE_LIST = [Trans_sh_His_Job_Que,Trans_sh_hfq_His_Job_Que,Trans_sz_His_Job_Que,Trans_sz_hfq_His_Job_Que,His_Dividend_Job_Que,His_KDJ_Job_Que,His_MACD_Job_Que,Meta_Info_Job_Que,Stock_Integrity_Check_Job_Que] 

Sh_Trans_Log_Que      = 'sh_trans_Que'
Sh_Trans_Hfq_Log_Que  = 'sh_trans_hfq_que'
Sz_Trans_Log_Que      = 'sz_trans_Que'
Sz_Trans_Hfq_Log_Que  = 'sz_trans_hfq_Que'
Dividend_His_Log_Que  = 'dividend_his_log_Que'
Stock_Meta_Que        = 'stock_meta_Que'
Trans_His_Recheck_Que = 'trans_his_recheck_Que'

'''
KDJ_His_Log_Que       = 'kdj_his_log_Que'
MACD_His_Log_Que      = 'macd_his_log_Que'
RSI_His_Log_Que       = 'rsi_his_log_Que'
BOLL_His_Log_Que      = 'boll_his_log_Que'
ASI_His_Log_Que       = 'asi_his_log_Que'
BIAS_His_Log_Que      = 'bias_his_log_Que'
VR_His_Log_Que        = 'vr_his_log_Que'
DMI_His_Log_Que        = 'dmi_his_log_Que'
KDJ_His_Log_Que,MACD_His_Log_Que,RSI_His_Log_Que,BOLL_His_Log_Que,ASI_His_Log_Que,BIAS_His_Log_Que,VR_His_Log_Que,
'''

LOG_MSG_QUE_NAME_LIST = [Sh_Trans_Log_Que,Sh_Trans_Hfq_Log_Que,Sz_Trans_Log_Que,Sz_Trans_Hfq_Log_Que,Dividend_His_Log_Que,Trans_His_Recheck_Que,Stock_Meta_Que]


Logger_List = [logging.getLogger(settings.LOGGER_NAME_LIST[i]) for i in range(len(settings.LOGGER_NAME_LIST))]

def start_msg_comsumer():
    rabbit_connection ,Rabbit_Channel = get_rabbit_channel()
    for buf_q in LOG_MSG_QUE_NAME_LIST:
        Rabbit_Channel.queue_declare(queue = buf_q, durable = True)

    for buf_q in JOB_MSG_QUE_LIST:
        Rabbit_Channel.queue_declare(queue = buf_q, durable = True)

    def common_callback(ch, method, properties, body,target_logger):
        ch.basic_ack(delivery_tag = method.delivery_tag)
        msg_body = json.loads(body.decode())
        try:
            if msg_body['type'] == 'error':
                target_logger.error(msg_body['msg_content'])
            else:
                target_logger.info(msg_body['msg_content'])
        except Exception as e:
            traceback.print_exc()
    bound_callbacks =[partial(common_callback, target_logger=Logger_List[i]) for i in range(len(Logger_List))] 
    for buf_i in range(len(LOG_MSG_QUE_NAME_LIST)):
        Rabbit_Channel.basic_consume(LOG_MSG_QUE_NAME_LIST[buf_i],bound_callbacks[buf_i])

    _thread.start_new_thread(Rabbit_Channel.start_consuming,())

def get_rabbit_channel():
    try:
        credentials = pika.PlainCredentials('admin', 'admin')
        v_host = 'debug_host'
        try:
            if settings.DEBUG:
                v_host = 'debug_host'
            else:
                v_host = 'filter_host'
        except:
            pass
        rabbit_connection = pika.BlockingConnection(pika.ConnectionParameters(host = '146.56.104.26',port = 5672,virtual_host = v_host,credentials = credentials))
        Rabbit_Channel = rabbit_connection.channel()
        return rabbit_connection,Rabbit_Channel
    except Exception as e:
        print(e)
        return None,None

def clear_queue_rabbit(que_name=''):
    try:
        rabbit_connection,Rabbit_Channel = get_rabbit_channel()
        Rabbit_Channel.queue_purge(queue=que_name)
        rabbit_connection.close()
    except:
        pass

def send_msg_to_rabbit(que_name='',msg_type='info',msg_ctt=''):
    try:
        rabbit_connection,Rabbit_Channel = get_rabbit_channel()
        msg_map = json.dumps({'type':msg_type,'msg_content':msg_ctt})
        Rabbit_Channel.basic_publish(exchange='',routing_key=que_name,body=msg_map)
        rabbit_connection.close()
    except:
        pass


def send_job_to_rabbit(que_name='',msg_type='job',job_infos=[]):
    rabbit_connection,Rabbit_Channel = get_rabbit_channel()
    try:
        for job_info in job_infos:
            msg_map = json.dumps({'type':msg_type,'msg_content':job_info})
            Rabbit_Channel.basic_publish(exchange='',routing_key=que_name,body=msg_map)
        rabbit_connection.close()
    except:
        pass


#同步消费一条消息
def get_a_job_rabbit(q_name):
    rabbit_connection,Rabbit_Channel = get_rabbit_channel()
    try:
        method_frame, header_frame, body =Rabbit_Channel.basic_get(queue=q_name)
        if method_frame:
            msg_body = json.loads(body.decode())
            # 手动确认消息
            Rabbit_Channel.basic_ack(method_frame.delivery_tag)    
            rabbit_connection.close()
            return msg_body , method_frame.delivery_tag
        else:
            return None,None
    except:
        return None,None

# 消息回执 
def ack_a_job_rabbit(dlv_tag):
    try:
        rabbit_connection,Rabbit_Channel = get_rabbit_channel()
        Rabbit_Channel.basic_ack(dlv_tag)    
        rabbit_connection.close()
    except:
        pass

# 读取一条队列的消息数量
def get_queue_size_rabbit(q_name):
    try:
        rabbit_connection,Rabbit_Channel = get_rabbit_channel()
        queue_info = Rabbit_Channel.queue_declare(queue=q_name, passive=True)
        rabbit_connection.close()
        return queue_info.method.message_count
    except:
        return 0