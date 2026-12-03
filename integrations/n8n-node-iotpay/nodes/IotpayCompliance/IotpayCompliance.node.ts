import type { INodeType, INodeTypeDescription } from 'n8n-workflow';

export class IotpayCompliance implements INodeType {
  description: INodeTypeDescription = {
    displayName: 'iotpay.eu EU Compliance Oracles',
    name: 'iotpayCompliance',
    group: ['transform'],
    version: 1,
    subtitle: '={{$parameter["operation"]}}',
    description: 'Deterministic EN 16931, Sanctions, GDPR PII, EUDAMED & DORA checks with Ed25519 VCs (Zero-PII RAM, Free Preview).',
    defaults: { name: 'iotpay.eu Compliance' },
    inputs: ['main'],
    outputs: ['main'],
    requestDefaults: {
      baseURL: 'https://iotpay.eu',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
    },
    properties: [
      {
        displayName: 'Operation',
        name: 'operation',
        type: 'options',
        noDataExpression: true,
        default: 'sanctionsScreen',
        options: [
          {
            name: 'Validate EN 16931 / XRechnung XML',
            value: 'validateEn16931',
            routing: { request: { method: 'POST', url: '/v1/validate', body: { xml_content: '={{$parameter["xmlContent"]}}' } } },
          },
          {
            name: 'Screen EU Sanctions & KYB',
            value: 'sanctionsScreen',
            routing: { request: { method: 'POST', url: '/v1/sanctions/screen', body: { entity_name: '={{$parameter["entityName"]}}', country_code: '={{$parameter["countryCode"]}}' } } },
          },
          {
            name: 'Redact GDPR PII',
            value: 'redactPii',
            routing: { request: { method: 'POST', url: '/v1/privacy/redact', body: { raw_text: '={{$parameter["rawText"]}}' } } },
          },
          {
            name: 'Verify EUDAMED UDI-DI',
            value: 'verifyEudamed',
            routing: { request: { method: 'POST', url: '/v1/eudamed/verify', body: { udi_di: '={{$parameter["udiDi"]}}', actor_srn: '={{$parameter["actorSrn"]}}' } } },
          },
          {
            name: 'Validate DORA ICT Provider & LEI',
            value: 'validateDora',
            routing: { request: { method: 'POST', url: '/v1/dora/validate', body: { provider_lei: '={{$parameter["providerLei"]}}', provider_name: '={{$parameter["entityName"]}}' } } },
          },
          {
            name: 'Simulate § 14a EnWG Grid Fee',
            value: 'gridQuote',
            routing: { request: { method: 'POST', url: '/v1/grid/quote', body: { postal_code: '={{$parameter["postalCode"]}}', annual_consumption_kwh: '={{$parameter["annualKwh"]}}', controllable_device_enwg14a: true } } },
          },
        ],
      },
      { displayName: 'Entity / Provider Name', name: 'entityName', type: 'string', default: '' },
      { displayName: 'Country Code', name: 'countryCode', type: 'string', default: 'DE' },
      { displayName: 'XML Content', name: 'xmlContent', type: 'string', default: '' },
      { displayName: 'Raw Text (PII)', name: 'rawText', type: 'string', default: '' },
      { displayName: 'EUDAMED UDI-DI', name: 'udiDi', type: 'string', default: '' },
      { displayName: 'EUDAMED Actor SRN', name: 'actorSrn', type: 'string', default: '' },
      { displayName: 'ISO 17442 LEI', name: 'providerLei', type: 'string', default: '' },
      { displayName: 'German Postal Code (PLZ)', name: 'postalCode', type: 'string', default: '45127' },
      { displayName: 'Annual Electricity (kWh)', name: 'annualKwh', type: 'number', default: 6500 },
    ],
  };
}
