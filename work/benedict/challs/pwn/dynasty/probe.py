import subprocess
p = subprocess.Popen(['/tmp/t'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
out, _ = p.communicate(b'hello\x00world\n')
print(repr(out))
