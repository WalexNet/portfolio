from app.tools.log_analyzer.analyzer import analyze


def test_ssh_fail_and_success():
    text = ('Nov 30 18:15:12 srv sshd[1123]: Failed password for invalid user demo from 203.0.113.8 port 1234 ssh2\n'
            'Nov 30 18:16:12 srv sshd[1123]: Accepted publickey for walter from 203.0.113.9 port 1235 ssh2')
    result = analyze(text)
    assert result['total'] == 2
    assert result['levels']['warning'] == 1
    assert result['top_ips'][0][0] == '203.0.113.8'
    assert any(label.startswith('SSH: autenticación') for label, _ in result['detections'])


def test_nginx_status_codes():
    text = ('192.0.2.1 - - [30/Nov/2026:18:24:11 +0100] "GET / HTTP/1.1" 200 200\n'
            '192.0.2.2 - - [30/Nov/2026:18:24:12 +0100] "GET /missing HTTP/1.1" 404 9\n'
            '192.0.2.3 - - [30/Nov/2026:18:24:13 +0100] "GET /fail HTTP/1.1" 503 2')
    result = analyze(text)
    assert result['levels'] == {'info': 1, 'warning': 1, 'critical': 1}


def test_filters_do_not_affect_global_stats():
    result = analyze('kernel: panic\nhello', severity='critical')
    assert result['total'] == 2
    assert result['matched'] == 1


def test_secret_redaction():
    result = analyze('Nov 30 18:15:12 srv app[123]: token=verysecret')
    assert 'verysecret' not in result['events'][0]['message']


def test_limit():
    try:
        analyze('x\n' * 50001)
    except ValueError:
        pass
    else:
        assert False, 'El límite de líneas debe aplicarse'
