# Shaastra CTF Writeup - Php Login

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** web / Php Login (104 pts)  
> **Target:** `http://34.100.195.217:8084`  
> **Flag:** `Shaastra{w0w_u_g03_y03r_a45w3r}`

## Challenge description (as given)

> SHAASTRA LEGACY VAULT — Authentication Node v0.9.4. The system status banner brags that encryption is MD5. Maybe that's not just a joke.
>
> `http://34.100.195.217:8084`
>
> Flag format: `Shaastra{...}`

## Step 1 - Inspect the login page

The page is a small PHP login form (`Server: Apache/2.4.72 (Debian)`, `X-Powered-By: PHP/8.6.1`). The footer says:

```text
SYSTEM STATUS: ONLINE | ENCRYPTION: MD5 (DEPRECATED)
```

and an HTML comment says the hash is currently set to something and should be upgraded to bcrypt.

## Step 2 - Recognise the MD5 loose-comparison issue

A common PHP mistake is comparing password hashes with `==` instead of `===`. In PHP 8, two numeric strings are compared numerically. A hex MD5 digest of the form `0e[0-9]+` is interpreted as the number zero. If the stored hash is also of that form, any password whose MD5 starts with `0e` and contains only digits afterwards satisfies the loose comparison.

A well-known password with that property is `240610708`:

```text
md5("240610708") = 0e462097431906509019562988736854
```

## Step 3 - Submit the password

```bash
curl -sS -X POST http://34.100.195.217:8084/ --data "password=240610708"
```

The response contained:

```html
Access Granted! Welcome back. Flag: Shaastra{w0w_u_g03_y03r_a45w3r}
```

## Remediation

- Never store passwords with MD5 (or any fast unsalted hash). Use `password_hash()` with `PASSWORD_DEFAULT` / Argon2id and verify with `password_verify()`.
- Use strict comparison (`===`) or `hash_equals()` for digest comparisons.
- Do not rely on loose typing for authentication decisions.

## Flag

```text
Shaastra{w0w_u_g03_y03r_a45w3r}
```
