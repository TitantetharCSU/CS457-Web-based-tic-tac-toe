import socket, threading, time, json
from server import Server
from test_gameplay import send

def run():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0)); port=probe.getsockname()[1]
    threading.Thread(target=Server().serve,args=(port,),daemon=True).start()
    time.sleep(.2)
    def join(pid):
        s=socket.create_connection(('127.0.0.1',port),timeout=3)
        send(s,'CONNECT','pending',pid,player_name=pid)
        return s,s.makefile('rb')
    def get(r,k):
        m=json.loads(r.readline()); assert m['type']==k,m; return m
    a,ar=join('Alice'); get(ar,'LOBBY_WAIT')
    b,br=join('Bob'); gid=get(ar,'GAME_START')['game_id']; get(br,'GAME_START')
    get(ar,'SCORE_UPDATE'); get(br,'SCORE_UPDATE')
    send(a,'MOVE',gid,'Alice',position=0)
    get(ar,'STATE_UPDATE'); get(br,'STATE_UPDATE')
    a.shutdown(socket.SHUT_RDWR); ar.close(); a.close()
    paused=get(br,'PLAYER_DISCONNECTED')['payload']; assert paused['paused']
    send(b,'MOVE',gid,'Bob',position=3); assert get(br,'ERROR')['payload']['code']=='GAME_PAUSED'
    a,ar=join('Alice'); x=get(ar,'STATE_RESUME'); y=get(br,'STATE_RESUME')
    assert x['game_id']==y['game_id']==gid
    for k in ('board','scores','current_turn','round'):
        assert x['payload'][k]==y['payload'][k]==paused[k]
    assert not x['payload']['paused']
    send(b,'MOVE',gid,'Bob',position=3); get(ar,'STATE_UPDATE'); get(br,'STATE_UPDATE')
    print('PASS: disconnect, pause, resume, state preservation and continued gameplay')
    ar.close(); br.close(); a.close(); b.close()
if __name__=='__main__': run()
