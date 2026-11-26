"""Record native IPbus UDP traffic without replacing or emulating the client."""
from contextlib import contextmanager
import json
import time

def summarize(path):
    result=dict(sent_datagrams=0,received_datagrams=0,sent_bytes=0,received_bytes=0,
                receive_errors=0,read_retry_events=0,connections=0)
    with open(path) as stream:
        for line in stream:
            event=json.loads(line);direction=event['direction']
            if direction in ('send','recv'):
                count=len(bytes.fromhex(event['hex']))
                prefix='sent' if direction=='send' else 'received'
                result[prefix+'_datagrams']+=1;result[prefix+'_bytes']+=count
            elif direction=='recv-error':result['receive_errors']+=1
            elif direction=='open':result['connections']+=1
            elif direction=='close':result['read_retry_events']+=len(event['read_retry_events'])
    return result

class TraceSocket:
    def __init__(self,socket,stream,connection):
        self.socket=socket;self.stream=stream;self.connection=connection
    def event(self,**values):
        self.stream.write(json.dumps(dict(connection=self.connection,monotonic_s=time.monotonic(),**values))+'\n')
        self.stream.flush()
    def send(self,data):
        self.event(direction='send',hex=data.hex())
        return self.socket.send(data)
    def recv(self,size):
        try:data=self.socket.recv(size)
        except Exception as error:
            self.event(direction='recv-error',error=repr(error));raise
        self.event(direction='recv',hex=data.hex());return data
    def __getattr__(self,name):return getattr(self.socket,name)

@contextmanager
def record(path):
    import client
    original=client.Client;counter=0
    with open(path,'x') as stream:
        class TracedClient(original):
            def __init__(self,*args,**kwargs):
                nonlocal counter
                super().__init__(*args,**kwargs);counter+=1
                self.s=TraceSocket(self.s,stream,counter)
                self.s.event(direction='open',peer=self.s.getpeername())
            def close(self):
                self.s.event(direction='close',read_retry_events=self.read_retry_events)
                super().close()
        client.Client=TracedClient
        try:yield
        finally:client.Client=original
