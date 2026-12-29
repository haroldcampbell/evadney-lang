use strict;
use warnings;
use IO::Socket::INET;
use Socket qw(SOL_SOCKET SO_RCVBUF SO_SNDBUF);
use Time::HiRes qw(time);

sub free_port {
    my $socket = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => 0,
        Proto => 'tcp', Listen => 1) or die "bind loopback: $!\n";
    print $socket->sockport, "\n";
}

sub connect_loopback {
    my ($port) = @_;
    my $deadline = time() + 2;
    my $socket;
    while (!$socket && time() < $deadline) {
        $socket = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => $port,
            Proto => 'tcp', Timeout => 0.05);
    }
    die "connect loopback $port: $!\n" unless $socket;
    $socket->autoflush(1);
    return $socket;
}

sub wait_for_path {
    my ($path) = @_;
    my $deadline = time() + 2;
    while (time() < $deadline) {
        return if -e $path;
        select undef, undef, undef, 0.005;
    }
    die "wait for $path\n";
}

sub socket_value {
    my ($socket, $option) = @_;
    my $value = getsockopt($socket, SOL_SOCKET, $option);
    die "getsockopt $option: $!\n" unless defined $value;
    return unpack('i', $value);
}

sub wait_for_full_socket {
    my ($socket, $response_bytes) = @_;
    my $send_capacity = socket_value($socket, SO_SNDBUF);
    my $receive_capacity = socket_value($socket, SO_RCVBUF);
    die "response does not exceed socket buffers\n"
        unless $response_bytes > $send_capacity + $receive_capacity;
    my $deadline = time() + 2;
    while (time() < $deadline) {
        # Darwin SO_NREAD is the byte count currently queued to this stream.
        my $queued = socket_value($socket, 0x1020);
        return if $queued >= $receive_capacity;
        select undef, undef, undef, 0.005;
    }
    die "non-reading client did not fill its receive buffer\n";
}

sub constrain_nonreader {
    my ($socket) = @_;
    setsockopt($socket, SOL_SOCKET, SO_RCVBUF, pack('i', 4096))
        or die "set receive buffer: $!\n";
}

sub send_all {
    my ($socket, $bytes) = @_;
    my $offset = 0;
    while ($offset < length($bytes)) {
        my $written = syswrite($socket, $bytes, length($bytes) - $offset, $offset);
        die "write: $!\n" unless defined $written && $written > 0;
        $offset += $written;
    }
}

sub read_all {
    my ($socket, $timeout) = @_;
    my $answer = '';
    local $SIG{ALRM} = sub { die "read deadline\n" };
    alarm($timeout // 2);
    while (1) {
        my $count = sysread($socket, my $part, 8192);
        die "read: $!\n" unless defined $count;
        last if $count == 0;
        $answer .= $part;
    }
    alarm 0;
    return $answer;
}

sub exchange {
    my ($port, $request, $split) = @_;
    my $socket = connect_loopback($port);
    if ($split) {
        my $at = index($request, "\r\n\r\n") + 4;
        send_all($socket, substr($request, 0, $at));
        send_all($socket, substr($request, $at));
    } else {
        send_all($socket, $request);
    }
    my $answer = read_all($socket);
    close $socket;
    return $answer;
}

sub parts {
    my ($answer) = @_;
    $answer =~ m{^HTTP/1\.1 ([0-9]{3})} or die "missing status: $answer\n";
    my $status = 0 + $1;
    my ($headers, $body) = split(/\r\n\r\n/, $answer, 2);
    return ($status, $headers, defined($body) ? $body : '');
}

sub request {
    my ($method, $path, $body, @headers) = @_;
    my $head = "$method $path HTTP/1.1\r\nHost: example";
    $head .= "\r\n$_" for @headers;
    return "$head\r\nContent-Length: " . length($body) . "\r\nConnection: close\r\n\r\n$body";
}

sub stop_server {
    my ($port) = @_;
    exchange($port, request('POST', '/terminate', '{}'), 0);
}

my ($mode, $port, $marker) = @ARGV;
if ($mode eq 'port') { free_port(); exit 0; }

if ($mode eq '8601') {
    my ($status, $headers, $body) = parts(exchange($port, request('GET', '/a?b=c', ''), 0));
    die unless $status == 200 && $headers =~ /Content-Type: text\/html; charset=utf-8/ && $body eq '<h1>/a?b=c</h1>';
} elsif ($mode eq '8602') {
    my $wire = "POST /headers HTTP/1.1\r\nHOST: example\r\ncontent-length: 4\r\nConnection: close\r\n\r\ndata";
    my ($status, $headers, $body) = parts(exchange($port, $wire, 1));
    my $lines = "{\n \"a\": 1\r}";
    my ($line_status, $line_headers, $line_body) = parts(exchange($port, request('POST', '/body', $lines), 1));
    my $binary = pack('C*', 0, 255, 13, 10, 1, 2, 3, 128);
    my ($binary_status, $binary_headers, $binary_body) = parts(exchange($port, request('POST', '/body', $binary), 1));
    die unless $status == 200 && $body eq '4|example|data' &&
        $line_status == 200 && $line_body eq $lines && $binary_status == 200 && $binary_body eq $binary;
} elsif ($mode eq '8603') {
    my ($put, $put_headers, $put_body) = parts(exchange($port, request('PUT', '/method', ''), 0));
    my ($delete, $delete_headers, $delete_body) = parts(exchange($port, request('DELETE', '/method', ''), 0));
    die unless $put == 200 && $put_body eq 'PUT' && $delete == 200 && $delete_body eq 'DELETE';
} elsif ($mode eq '8604') {
    my ($bad) = parts(exchange($port, "BAD\r\n\r\n", 0));
    my ($large_headers) = parts(exchange($port, "GET / HTTP/1.1\r\nX-Large: " . ('x' x 8190) . "\r\n\r\n", 0));
    my ($large_body) = parts(exchange($port, request('POST', '/called', 'x' x 65), 0));
    die unless $bad == 400 && $large_headers == 431 && $large_body == 413;
} elsif ($mode eq '8605') {
    my ($transfer) = parts(exchange($port, "POST /called HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n", 0));
    my ($lengths) = parts(exchange($port, "POST /called HTTP/1.1\r\nHost: x\r\nContent-Length: 1\r\nContent-Length: 2\r\n\r\nx", 0));
    die unless $transfer == 501 && $lengths == 400;
} elsif ($mode eq '8606') {
    my $answer = exchange($port, request('GET', '/inject', ''), 0);
    my ($status) = parts($answer);
    die unless $status == 500 && $answer !~ /X-Evil/;
    for my $path ('/empty-header', '/bad-header-token', '/transfer-header', '/content-type-header') {
        my $refused = exchange($port, request('GET', $path, ''), 0);
        my ($refused_status) = parts($refused);
        die "$path was not refused\n" unless $refused_status == 500;
    }
} elsif ($mode eq '8607') {
    my ($status, $headers, $body) = parts(exchange($port, request('HEAD', '/head', ''), 0));
    die unless $status == 200 && $headers =~ /Content-Length: 5/ && $body eq '';
} elsif ($mode eq '8608') {
    my ($ok, $ok_headers, $ok_body) = parts(exchange($port, request('POST', '/', '{"value":42}', 'Content-Type: application/json'), 0));
    my ($bad, $bad_headers, $bad_body) = parts(exchange($port, request('POST', '/', 'not-json', 'Content-Type: application/json'), 0));
    my ($method, $method_headers, $method_body) = parts(exchange($port, request('GET', '/', ''), 0));
    my ($large, $large_headers, $large_body) = parts(exchange($port, request('POST', '/', '"' . ('x' x 300) . '"'), 0));
    die unless $ok == 200 && $ok_body eq '{"value":42}' && $bad == 400 && $bad_body =~ /malformed_json/ &&
        $method == 405 && $method_body =~ /method/ && $large == 413 && $large_body =~ /request_too_large/;
	stop_server($port);
    print "ok\n";
    exit 0;
} elsif ($mode eq '028-m5') {
    my $peer = connect_loopback($port);
    my $start = time();
    send_all($peer, request('POST', '/', '"slow"', 'Content-Type: application/json'));
    my ($status, undef, $body) = parts(read_all($peer, 8));
    my $elapsed = time() - $start;
    stop_server($port);
    die "M5 returned $status $body after ${elapsed}s\n"
        unless $status == 503 && $body eq '{"error":"cancelled"}' && $elapsed >= 0.12 && $elapsed < 2;
    print "ok\n";
    exit 0;
} elsif ($mode eq '8609') {
    my $early = connect_loopback($port);
    send_all($early, "GET /method HTTP/1.1\r\nHost: example\r\n");
    my $waiting = connect_loopback($port);
    send_all($waiting, request('GET', '/slow', ''));
    wait_for_path($marker);
    send_all($early, "Content-Length: 0\r\nConnection: close\r\n\r\n");
    my ($slow_status, $slow_headers, $slow_body) = parts(read_all($waiting));
    my ($early_status, $early_headers, $early_body) = parts(read_all($early));
    die unless $slow_status == 200 && $slow_body eq 'slow' && $early_status == 200 && $early_body eq 'GET';
    close $early;
    close $waiting;
    my $idle = connect_loopback($port);
    my ($first, $first_headers, $first_body) = parts(exchange($port, request('GET', '/method', ''), 0));
    die unless $first == 200 && $first_body eq 'GET';
    my $slow = connect_loopback($port);
    constrain_nonreader($slow);
    send_all($slow, request('GET', '/large', ''));
    wait_for_full_socket($slow, 1048576);
    my $backlog = connect_loopback($port);
    send_all($backlog, request('GET', '/method', ''));
    close $idle;
    my ($status, $headers, $body) = parts(read_all($backlog));
    die unless $status == 200 && $body eq 'GET';
    close $backlog;
    stop_server($port);
    read_all($slow);
    close $slow;
    print "ok\n";
    exit 0;
} elsif ($mode eq '8610') {
    my $socket = connect_loopback($port);
    send_all($socket, "GET / HTTP/1.1\r\nHost");
    my $answer = read_all($socket);
    die unless $answer eq '';
    close $socket;
} elsif ($mode eq '8611') {
    my $slow = connect_loopback($port);
    constrain_nonreader($slow);
    send_all($slow, request('GET', '/large', ''));
    wait_for_full_socket($slow, 1048576);
    stop_server($port);
    read_all($slow);
    close $slow;
    print "ok\n";
    exit 0;
} elsif ($mode eq '8620') {
    my ($slash, $slash_headers, $slash_body) = parts(exchange($port, request('GET', '/tasks/a%2Fb', ''), 0));
    my ($utf8, $utf8_headers, $utf8_body) = parts(exchange($port, request('GET', '/tasks/caf%C3%A9', ''), 0));
    my ($escape) = parts(exchange($port, request('GET', '/tasks/%zz', ''), 0));
    my ($encoding) = parts(exchange($port, request('GET', '/tasks/%FF', ''), 0));
    my ($trailing) = parts(exchange($port, request('GET', '/tasks/', ''), 0));
    my ($empty) = parts(exchange($port, request('GET', '/tasks//new', ''), 0));
    my ($double_root) = parts(exchange($port, request('GET', '//', ''), 0));
    die unless $slash == 200 && $slash_body eq 'a/b' &&
        $utf8 == 200 && $utf8_body eq pack('C*', 99, 97, 102, 195, 169) && $escape == 400 && $encoding == 400 &&
        $trailing == 404 && $empty == 404 && $double_root == 404;
} elsif ($mode eq '8621') {
    my ($after, $after_headers, $after_body) = parts(exchange($port, request('GET', '/tasks/new', ''), 0));
    my ($before, $before_headers, $before_body) = parts(exchange($port, request('GET', '/other/new', ''), 0));
    my ($left, $left_headers, $left_body) = parts(exchange($port, request('GET', '/a/b', ''), 0));
    die unless $after == 200 && $after_body eq 'literal' && $before == 200 && $before_body eq 'literal' &&
        $left == 200 && $left_body eq 'left';
} elsif ($mode eq '8622') {
    my ($missing, $missing_headers, $missing_body) = parts(exchange($port, request('GET', '/missing', ''), 0));
    my ($post, $post_headers, $post_body) = parts(exchange($port, request('POST', '/tasks/new', ''), 0));
    my ($method, $method_headers, $method_body) = parts(exchange($port, request('PUT', '/tasks/new', ''), 0));
    my ($head, $head_headers, $head_body) = parts(exchange($port, request('HEAD', '/head', ''), 0));
    die unless $missing == 404 && $missing_headers =~ /Content-Type: text\/plain/ &&
        $post == 201 && $post_body eq 'post' && $method == 405 &&
        $method_headers =~ /Allow: GET, HEAD, POST/ && $method_headers =~ /Content-Type: text\/plain/ &&
        $head == 200 && $head_headers =~ /Content-Length: 5/ && $head_body eq '';
} elsif ($mode eq '8640') {
    my ($status, $headers, $body) = parts(exchange($port, request('GET', '/cookies-read', '',
        "Cookie: \tfirst=one ; broken ; =nameless; bad name=value; quoted=\"x y\"\t",
        'Cookie: first=two; Case=upper; case=lower; empty='), 0));
    die unless $status == 200 && $body eq "one|\"x y\"|upper|lower||";
} elsif ($mode eq '8641') {
    my ($status, $headers, $body) = parts(exchange($port, request('GET', '/cookies-write', ''), 0));
    my @cookies = ($headers =~ /^Set-Cookie: ([^\r\n]*)/mg);
    my @expected = (
        'session=one; Path=/; HttpOnly; Secure; SameSite=Lax',
        'lasting=two; Path=/app; Max-Age=42; HttpOnly; Secure; SameSite=Lax',
        'script=three; Path=/; Secure; SameSite=Lax',
        'plain=four; Path=/; HttpOnly; SameSite=Lax',
        'strict=five; Path=/; HttpOnly; Secure; SameSite=Strict',
        'cross=six; Path=/; HttpOnly; Secure; SameSite=None',
        'gone=; Path=/app; Max-Age=0; HttpOnly; SameSite=Lax',
        '__Secure-gone=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax',
        '__Host-gone=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax',
    );
    die unless $status == 200 && $body eq 'cookies' && "@cookies" eq "@expected";
} else {
    die "unknown mode $mode\n";
}

stop_server($port);
print "ok\n";
