"""Read legacy and current nebula-cert print -json output."""
import base64
import textwrap

from ansible.errors import AnsibleFilterError


def certificate(value):
    if isinstance(value, list):
        if len(value) != 1:
            raise AnsibleFilterError('Expected one Nebula certificate')
        value = value[0]
    details = dict(value['details'])
    details['networks'] = details.get('networks', details.get('ips')) or []
    details['unsafeNetworks'] = details.get('unsafeNetworks', details.get('subnets')) or []
    details['groups'] = details.get('groups') or []
    return dict(value, details=details, curve=value.get('curve', details.get('curve')))


def public_key(cert):
    """Encode the hexadecimal public key for nebula-cert sign -in-pub."""
    # Keep this conversion until all supported Nebula versions can export PEM
    # directly from a certificate: https://github.com/slackhq/nebula/issues/2146
    formats = {'CURVE25519': ('X25519', 32), 'P256': ('P256', 65)}
    if cert['curve'] not in formats or cert['details']['isCa']:
        raise AnsibleFilterError('Expected a supported Nebula host certificate')
    label, length = formats[cert['curve']]
    key = bytes.fromhex(cert.get('publicKey', cert['details'].get('publicKey')))
    if len(key) != length:
        raise AnsibleFilterError('Invalid Nebula public key length')
    banner = 'NEBULA ' + label + ' PUBLIC KEY'
    body = textwrap.fill(base64.b64encode(key).decode('ascii'), 64)
    return '-----BEGIN {}-----\n{}\n-----END {}-----'.format(banner, body, banner)


class FilterModule:
    def filters(self):
        return {'nebula_certificate': certificate, 'nebula_public_key': public_key}
