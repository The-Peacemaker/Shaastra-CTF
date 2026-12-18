# web / Php Login

Target: `http://34.100.195.217:8084`

The page banner advertised `MD5 (DEPRECATED)`. The login used PHP loose comparison
(`==`) on MD5 hashes. Password `240610708` hashes to `0e462097431906509019562988736854`,
which PHP treats as numeric zero in a loose comparison.

Run `bash solve.sh` (or the equivalent `curl` command in `WRITEUPS/Php_Login.md`).
Flag: `Shaastra{w0w_u_g03_y03r_a45w3r}`.
