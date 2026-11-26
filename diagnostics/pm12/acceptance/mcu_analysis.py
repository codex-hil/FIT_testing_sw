"""Shared live/offline MCU reply checks and bounded read-only busy handling."""
import argparse
import json
from pathlib import Path
import re
import time

COMMANDS=('@PING','RS','@HW','@PGTIME','@TEMP','@TDC 0 83','@TDC 1 83',
          '@TDC 2 83','@PLL','@FPGA','@FPGATEST','@INA 4','@INA 5','@INA 6','@POWER')
BUSY_QUERIES=frozenset(('@INA 4','@INA 5','@INA 6','@POWER'))

def retryable_busy(command,reply):
    lines=reply.splitlines()
    return command in BUSY_QUERIES and bool(lines) and all(line=='ERR I2C BUSY' for line in lines)


def validate_reply(command,reply,serial):
    if not reply or 'ERR ' in reply:raise RuntimeError('MCU command failed: '+repr(dict(command=command,reply=reply)))
    if command=='@PING' and reply!='PONG\r\n':raise RuntimeError('PING mismatch')
    if command=='RS' and (not re.search(r'Board S/N:\s*'+re.escape(str(serial))+r'\b',reply) or 'Board power ON, OK' not in reply):raise RuntimeError('Wrong board or power state')
    if command=='@FPGATEST' and reply!='FPGA TEST PASS 32 RESTORED\r\n':raise RuntimeError('MCU-FPGA walking patterns/restoration failed')
    if command.startswith('@TDC') and '8010' not in reply:raise RuntimeError('Unexpected TDC ID')
    if command=='@TEMP' and not re.search(r'REG=03\s+C3',reply):raise RuntimeError('Unexpected temperature sensor ID')


def capture_query(uart,command,capture,attempts,sleep=time.sleep):
    """Only all-BUSY replies to four explicit sensor queries may repeat.

    Each raw reply is retained; no write, scratch test, timeout or other error
    is retried. Firmware can defer main-loop I2C while temperature ISR is pending.
    """
    for index in range(3):
        row=capture(uart,command);attempts.append(dict(command=command,attempt=index+1,response=row))
        busy=retryable_busy(command,row['reply'])
        if not busy or index==2:return row
        attempts[-1]['busy_observation']=capture(uart,'@I2C')
        sleep(.25 if index==0 else .5)


def analyze(record,serial):
    rows=record.get('records',[]);errors=[]
    if [row['command'] for row in rows]!=list(COMMANDS):errors.append('Incomplete MCU command sequence')
    for row in rows:
        try:validate_reply(row['command'],row['reply'],serial)
        except RuntimeError as error:errors.append(str(error))
    if 'command_attempts' in record:
        for row in rows:
            attempts=[item for item in record['command_attempts'] if item['command']==row['command']]
            if (not attempts or len(attempts)>3 or [item['attempt'] for item in attempts]!=list(range(1,len(attempts)+1))
                or attempts[-1]['response']!=row
                or any(not retryable_busy(row['command'],item['response']['reply']) for item in attempts[:-1])):
                errors.append('Inconsistent/forbidden query retry history: '+row['command'])
    retries=[row for row in record.get('command_attempts',[]) if row['attempt']>1]
    return dict(status='PASS' if not errors and record.get('status')=='PASS' else 'ERROR',
                commands=len(rows),query_retries=len(retries),errors=errors,
                scope='Finite UART/chip-ID/restored SPI functional checks; sensor numbers are uncalibrated observations')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--serial',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=analyze(json.loads(a.source.read_text()),a.serial)
    with a.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result));raise SystemExit(0 if result['status']=='PASS' else 1)
