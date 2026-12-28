use strict;
use warnings;
use IO::Socket::INET;
use Socket qw(SOL_SOCKET SO_RCVBUF);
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

sub send_request {
    my ($socket, $path) = @_;
    print $socket "GET /$path HTTP/1.1\r\nHost: example\r\nConnection: close\r\n\r\n"
        or die "send: $!\n";
}

sub read_all {
    my ($socket) = @_;
    my $answer = '';
    local $SIG{ALRM} = sub { die "read deadline\n" };
    alarm 10;
    while (1) {
        my $count = sysread($socket, my $part, 65536);
        die "read: $!\n" unless defined $count;
        last if $count == 0;
        $answer .= $part;
    }
    alarm 0;
    return $answer;
}

sub decode_chunks {
    my ($wire) = @_;
    my ($headers, $chunks) = split(/\r\n\r\n/, $wire, 2);
    die "not chunked\n" unless $headers =~ /Transfer-Encoding: chunked/i;
    my $body = '';
    while (1) {
        $chunks =~ s/^([0-9a-f]+)\r\n//i or die "chunk size\n";
        my $size = hex($1);
        last if $size == 0;
        die "short chunk\n" if length($chunks) < $size + 2;
        $body .= substr($chunks, 0, $size, '');
        substr($chunks, 0, 2, '') eq "\r\n" or die "chunk end\n";
    }
    return $body;
}

sub exchange {
    my ($port, $path) = @_;
    my $socket = connect_loopback($port);
    send_request($socket, $path);
    my $answer = read_all($socket);
    close $socket;
    return $answer;
}

my $port = $ARGV[-1];
my @labels = qw(alpha beta gamma);
my @sockets;
for my $label (@labels) {
    my $socket = connect_loopback($port);
    setsockopt($socket, SOL_SOCKET, SO_RCVBUF, pack('i', 4096)) or die "rcvbuf: $!\n";
    send_request($socket, $label);
    push @sockets, $socket;
}
for my $index (0 .. $#labels) {
    my $body = decode_chunks(read_all($sockets[$index]));
    close $sockets[$index];
    my $zero = "$labels[$index]" . '0:2097152:10485760';
    my $one = "$labels[$index]" . '1:2097152:10485760';
    die "capture $labels[$index]\n" unless length($body) == 1048576 + length($zero) + length($one) &&
        substr($body, 1048576) eq $zero . $one;
}
my $collected = exchange($port, 'collect');
die "collect response\n" unless $collected =~ /collected$/;
exchange($port, 'terminate');
print "ok\n";
