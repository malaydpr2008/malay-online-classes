"""The shared sign-in (slice 026g): the main site as OpenID Connect provider for the owner's sites.

The provider itself is allauth's (`allauth.idp.oidc`); this package adds only what the spec asks:
refusals before sign-in and the plain screen (`views`), the facts a site receives (`adapter`), site
rules (`sites`), one log line per outcome (`log`) and a fake requesting site for tests (`testsite`).
"""
