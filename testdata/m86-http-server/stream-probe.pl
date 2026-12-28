use strict;
use warnings;
use Errno qw(EAGAIN EWOULDBLOCK EINTR EPIPE ECONNRESET);
use Fcntl qw(F_GETFL F_SETFL O_NONBLOCK);
use IO::Select;
use IO::Socket::INET;
use Socket qw(SOL_SOCKET SO_RCVBUF SO_SNDBUF SHUT_WR);
use Time::HiRes qw(time);

sub connect_loopback {
    my ($port) = @_;
    my $deadline = time() + 3;
    my $socket;
    while (!$socket && time() < $deadline) {
        $socket = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => $port,
            Proto => 'tcp', Timeout => 0.05);
    }
    die "connect: $!\n" unless $socket;
    $socket->autoflush(1);
    return $socket;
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

sub request {
    my ($method, $path, $version, $length) = @_;
    $version //= '1.1';
    $length //= 0;
    return "$method $path HTTP/$version\r\nHost: example\r\nContent-Length: $length\r\nConnection: close\r\n\r\n";
}

sub read_all {
    my ($socket, $seconds) = @_;
    $seconds //= 8;
    my $answer = '';
    local $SIG{ALRM} = sub { die "read deadline\n" };
    alarm $seconds;
    while (1) {
        my $count = sysread($socket, my $part, 65536);
        die "read: $!\n" unless defined $count;
        last if $count == 0;
        $answer .= $part;
    }
    alarm 0;
    return $answer;
}

sub exchange {
    my ($port, $wire) = @_;
    my $socket = connect_loopback($port);
    send_all($socket, $wire);
    my $answer = read_all($socket);
    close $socket;
    return $answer;
}

sub parts {
    my ($wire) = @_;
    $wire =~ /^HTTP\/1\.1 ([0-9]{3})/ or die "status: $wire\n";
    my $status = 0 + $1;
    my ($headers, $body) = split(/\r\n\r\n/, $wire, 2);
    return ($status, $headers, defined($body) ? $body : '');
}

sub decode_chunks {
    my ($wire, $complete) = @_;
    my ($headers, $chunks) = split(/\r\n\r\n/, $wire, 2);
    die "not chunked\n" unless $headers =~ /Transfer-Encoding: chunked/i;
    my $body = '';
    my $ended = 0;
    while (defined($chunks) && length($chunks)) {
        $chunks =~ s/^([0-9a-f]+)\r\n//i or die "chunk size\n";
        my $size = hex($1);
        if ($size == 0) { $ended = 1; last; }
        die "short chunk\n" if length($chunks) < $size + 2;
        $body .= substr($chunks, 0, $size, '');
        substr($chunks, 0, 2, '') eq "\r\n" or die "chunk end\n";
    }
    die "missing final chunk\n" if $complete && !$ended;
    die "unexpected final chunk\n" if !$complete && $ended;
    return $body;
}

sub wait_path {
    my ($path, $seconds) = @_;
    my $deadline = time() + ($seconds // 3);
    while (time() < $deadline) {
        return if -e $path;
        select undef, undef, undef, 0.005;
    }
    die "marker $path\n";
}

sub stop_server { my ($port) = @_; exchange($port, request('GET', '/terminate')); }

sub socket_value {
    my ($socket, $option) = @_;
    my $value = getsockopt($socket, SOL_SOCKET, $option);
    die "getsockopt: $!\n" unless defined $value;
    return unpack('i', $value);
}

sub constrain {
    my ($socket) = @_;
    setsockopt($socket, SOL_SOCKET, SO_RCVBUF, pack('i', 4096)) or die "rcvbuf: $!\n";
}

sub wait_full {
    my ($socket, $response_bytes) = @_;
    my $capacity = socket_value($socket, SO_RCVBUF);
    die "response not larger than buffers\n" unless $response_bytes > $capacity + socket_value($socket, SO_SNDBUF);
    my $deadline = time() + 2;
    my $queued = 0;
    my $last = -1;
    my $stable = 0;
    while (time() < $deadline) {
        $queued = socket_value($socket, 0x1020);
        if ($queued >= $capacity - 32768 && $queued == $last) {
            $stable++;
            return if $stable >= 10;
        } else {
            $stable = 0;
        }
        $last = $queued;
        select undef, undef, undef, 0.005;
    }
    die "socket did not fill queued=$queued capacity=$capacity\n";
}

sub upload {
    my ($port) = @_;
    my $socket = connect_loopback($port);
    my $body = 'x' x (3 * 1024 * 1024);
    my $wire = request('POST', '/upload', '1.1', length($body)) . $body;
    fcntl($socket, F_SETFL, fcntl($socket, F_GETFL, 0) | O_NONBLOCK) or die "nonblock: $!\n";
    my ($offset, $answer, $write_closed, $read_closed) = (0, '', 0, 0);
    my $deadline = time() + 4;
    my $readers = IO::Select->new($socket);
    my $writers = IO::Select->new($socket);
    while (time() < $deadline) {
        if ($offset < length($wire)) {
            for my $ready ($writers->can_write(0.01)) {
                my $count = syswrite($ready, $wire, length($wire) - $offset, $offset);
                if (defined $count) { $offset += $count; }
                elsif (!$!{EAGAIN} && !$!{EWOULDBLOCK} && !$!{EINTR}) { die "upload write at $offset: $!\n"; }
            }
        } elsif (!$write_closed) {
            shutdown($socket, SHUT_WR) or die "upload shutdown: $!\n";
            $write_closed = 1;
        }
        for my $ready ($readers->can_read(0.01)) {
            my $count = sysread($ready, my $part, 65536);
            if (defined($count) && $count > 0) { $answer .= $part; }
            elsif (defined($count)) { $readers->remove($socket); $read_closed = 1; }
            elsif (!$!{EAGAIN} && !$!{EWOULDBLOCK} && !$!{EINTR} && !$!{ECONNRESET}) { die "upload read: $!\n"; }
        }
        if ($offset == length($wire) && !$write_closed) {
            shutdown($socket, SHUT_WR) or die "upload shutdown: $!\n";
            $write_closed = 1;
        }
        last if $offset == length($wire) && ($read_closed || $answer =~ /\r\n\r\n.*request_too_large/s);
    }
    die "upload deadline offset=$offset response=$answer\n"
        unless $offset == length($wire) && $answer =~ /\r\n\r\n.*request_too_large/s;
    die "upload truncated $offset/" . length($wire) . "\n" unless $offset == length($wire);
    my ($status) = parts($answer);
    die "upload status $status\n" unless $status == 413;
}

sub early_answer {
    my ($port, $header, $body, $pause) = @_;
    my $socket = connect_loopback($port);
    local $SIG{ALRM} = sub { die "early answer deadline\n" };
    alarm 12;
    send_all($socket, $header);
    if ($pause) {
        for (my $at = 0; $at < length($body); $at += 100000) {
            my $part = substr($body, $at, 100000);
            send_all($socket, $part);
            select undef, undef, undef, $pause;
        }
    } else {
        send_all($socket, $body);
    }
    shutdown($socket, SHUT_WR) or die "early shutdown: $!\n";
    my $wire = read_all($socket, 8);
    alarm 0;
    close $socket;
    my ($status) = parts($wire);
    die "early answer status $status\n" unless $status >= 400 && $status <= 599;
}

my ($mode, $port, $marker) = @ARGV;

if ($mode eq '8660') {
    my $wire = exchange($port, request('GET', '/ordered'));
    my $body = decode_chunks($wire, 1);
    die "ordered $body\n" unless $body eq 'body-one-two' && $wire !~ /Content-Length:/i;
    my $old = exchange($port, request('GET', '/ordered', '1.0'));
    my ($old_status, $old_headers, $old_body) = parts($old);
    die "http10\n" unless $old_status == 200 && $old_body eq 'body-one-two' && $old_headers !~ /Transfer-Encoding|Content-Length/i;
    my $head = exchange($port, request('HEAD', '/head'));
    my ($head_status, $head_headers, $head_body) = parts($head);
    die "head\n" unless $head_status == 200 && $head_body eq '' && $head_headers =~ /Transfer-Encoding: chunked/i && !-e "$marker.head-next";
    my $ordinary = exchange($port, request('GET', '/ordinary'));
    die "ordinary changed\n" unless $ordinary =~ /Content-Length: 8\r\nConnection: close\r\n\r\nordinary$/ && $ordinary !~ /Transfer-Encoding/i;
    for my $path ('/stream-length', '/stream-transfer') {
        my ($status) = parts(exchange($port, request('GET', $path)));
        die "$path accepted\n" unless $status == 500;
    }
} elsif ($mode eq '8661') {
    my $stream = connect_loopback($port);
    send_all($stream, request('GET', '/waiting'));
    wait_path("$marker.waiting");
    my ($status, $headers, $body) = parts(exchange($port, request('GET', '/ok')));
    die "other request\n" unless $status == 200 && $body eq 'ok';
    my $stream_wire = read_all($stream);
    close $stream;
    die "waiting body\n" unless decode_chunks($stream_wire, 1) eq 'startend';
    die "waiting state\n" unless -e "$marker.waited";
} elsif ($mode eq '8662') {
    my @blocked;
    for my $path ('/large', '/large', '/backpressure', '/backpressure') {
        my $socket = connect_loopback($port);
        constrain($socket);
        send_all($socket, request('GET', $path));
        push @blocked, $socket;
    }
    wait_full($_, 1048576) for @blocked;
    my ($status, $headers, $body) = parts(exchange($port, request('GET', '/ok')));
    die "write timeout did not free capacity\n" unless $status == 200 && $body eq 'ok';
    die "Next ran under backpressure\n" if -e "$marker.backpressure-next";
    close $_ for @blocked;
} elsif ($mode eq '8663') {
    my @leaving;
    for my $index (0 .. 3) {
        my $socket = connect_loopback($port);
        send_all($socket, request('GET', "/leave$index"));
        push @leaving, $socket;
    }
    wait_path($marker . ".leave$_" . '.waiting') for 0 .. 3;
    close $_ for @leaving;
    my ($status, $headers, $body) = parts(exchange($port, request('GET', '/ok')));
    die "departures not noticed\n" unless $status == 200 && $body eq 'ok';
    die "Next called after leave\n" if grep { my $path = $marker . ".leave$_" . '.again'; -e $path } 0 .. 3;
    my $half = connect_loopback($port);
    send_all($half, request('GET', '/half'));
    wait_path("$marker.half.waiting");
    shutdown($half, SHUT_WR) or die "half shutdown: $!\n";
    my $half_wire = read_all($half);
    close $half;
    die "stream half close was finalized\n" if $half_wire =~ /0\r\n\r\n$/;
    die "Next called after stream EOF\n" if -e "$marker.half.waiting" && $half_wire =~ /end/;
    my $ordinary_half = connect_loopback($port);
    send_all($ordinary_half, request('GET', '/ordinary'));
    shutdown($ordinary_half, SHUT_WR) or die "ordinary shutdown: $!\n";
    my (undef, undef, $ordinary_body) = parts(read_all($ordinary_half));
    close $ordinary_half;
    die "ordinary half close lost answer\n" unless $ordinary_body eq 'ordinary';
    my $failed = exchange($port, request('GET', '/negative'));
    die "failed part was finalized\n" unless decode_chunks($failed, 0) eq 'start';
} elsif ($mode eq '8665') {
    my $oversized = exchange($port, request('GET', '/oversized'));
    die "oversized part was finalized\n" unless decode_chunks($oversized, 0) eq 'start';
    for my $path ('/invalid-204', '/invalid-304') {
        my ($status) = parts(exchange($port, request('GET', $path)));
        die "$path streamed\n" unless $status == 500;
    }
    my $waiting = connect_loopback($port);
    send_all($waiting, request('GET', '/huge-wait'));
    wait_path("$marker.huge.waiting");
    stop_server($port);
    my $left = read_all($waiting);
    close $waiting;
    die "waiting stream completed during shutdown\n" if $left =~ /0\r\n\r\n$/;
    print "ok\n";
    exit 0;
} elsif ($mode eq '8666') {
    upload($port) for 1 .. 100;
} elsif ($mode eq '8667') {
    my @quiet;
    for (0 .. 3) {
        my $socket = connect_loopback($port);
        send_all($socket, request('GET', '/quiet'));
        my $count = sysread($socket, my $headers, 65536);
        die "quiet headers\n" unless defined($count) && $count > 0 && $headers =~ /Transfer-Encoding: chunked/i;
        push @quiet, $socket;
    }
    wait_path("$marker.quiet.waiting");
    close $_ for @quiet;
    my ($status, undef, $body) = parts(exchange($port, request('GET', '/ok')));
    die "quiet streams retained capacity\n" unless $status == 200 && $body eq 'ok';
    die "quiet Next called again\n" if -e "$marker.quiet.again";
    my $eof = connect_loopback($port);
    send_all($eof, request('GET', '/eof'));
    shutdown($eof, SHUT_WR) or die "eof shutdown: $!\n";
    read_all($eof);
    close $eof;
    die "Next called after EOF arrived with request\n" if -e "$marker.eof.called";
} elsif ($mode eq '8668') {
    my $flood = connect_loopback($port);
    send_all($flood, request('GET', '/flood'));
    my $count = sysread($flood, my $headers, 65536);
    die "flood headers\n" unless defined($count) && $count > 0;
    wait_path("$marker.flood.quiet.waiting");
    my @senders;
    for my $sender (0 .. 3) {
        my $pid = fork();
        die "fork: $!\n" unless defined $pid;
        if ($pid == 0) {
            my $sent = 0;
            $SIG{TERM} = sub { exit 0 };
            while (1) {
                my $written = syswrite($flood, 'x' x 262144);
                last unless defined($written) && $written > 0;
                $sent += $written;
                if ($sent >= 2097152 && !-e "$marker.flood.sending$sender") {
                    open my $ready, '>', "$marker.flood.sending$sender" or die "marker: $!\n";
                    print {$ready} "ready";
                    close $ready;
                }
            }
            exit 0;
        }
        push @senders, $pid;
    }
    wait_path("$marker.flood.sending$_") for 0 .. 3;
    my ($status, undef, $body) = parts(exchange($port, request('GET', '/ok')));
    die "flood blocked another client\n" unless $status == 200 && $body eq 'ok';
    kill 'TERM', $_ for @senders;
    waitpid($_, 0) for @senders;
    close $flood;
} elsif ($mode eq '8669') {
    my $three = 'y' x 3000000;
    early_answer($port, request('POST', '/ok', '1.1', 20000000), 'y' x 20000000, 0);
    early_answer($port, "POST /ok HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n", "f4240\r\n" . $three, 0);
    early_answer($port, "POST /ok HTTP/1.1\r\nHost: x\r\nContent-Length: 3000000\r\nBad Header: 1\r\n\r\n", $three, 0);
    early_answer($port, "POST /ok HTTP/9.9\r\nContent-Length: 3000000\r\n\r\n", $three, 0);
    early_answer($port, "GET / HTTP/1.1\r\nX: " . ('z' x 9000), $three, 0);
    early_answer($port, request('POST', '/ok', '1.1', 3000000), $three, 0.04);
}

stop_server($port);
print "ok\n";
