/**
 * <iotpay-enwg14a-widget> — Embeddable § 14a EnWG Grid-Fee Preview Web Component
 * License: MIT | Free Technical Preview (§ 521 BGB) · Zero Ads · Zero Affiliate Links · Zero PII
 */
(function () {
  if (typeof window === "undefined" || window.customElements.get("iotpay-enwg14a-widget")) return;

  class IotpayEnwg14aWidget extends HTMLElement {
    connectedCallback() {
      const endpoint = this.getAttribute("endpoint") || "https://iotpay.eu/v1/grid/quote";
      const shadow = this.attachShadow({ mode: "open" });
      shadow.innerHTML = `
        <style>
          :host { display: block; font-family: system-ui, -apple-system, sans-serif; max-width: 460px; }
          .box { background: #0f172a; color: #e2e8f0; border: 1px solid #334155; border-radius: 12px; padding: 16px; }
          .title { font-size: 15px; font-weight: 700; color: #fff; margin: 0 0 4px; }
          .sub { font-size: 11px; color: #94a3b8; margin: 0 0 12px; }
          .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
          label { font-size: 11px; color: #cbd5e1; display: block; margin-bottom: 3px; }
          input, select { width: 100%; box-sizing: border-box; background: #020617; color: #fff; border: 1px solid #334155; border-radius: 6px; padding: 6px 8px; font-size: 12px; }
          .checks { display: flex; gap: 10px; flex-wrap: wrap; margin: 10px 0; font-size: 12px; }
          button { width: 100%; background: #059669; color: #fff; border: none; border-radius: 8px; padding: 9px; font-weight: 600; font-size: 13px; cursor: pointer; }
          button:hover { background: #10b981; }
          .out { margin-top: 10px; background: #020617; border: 1px solid #1e293b; border-radius: 8px; padding: 10px; font-size: 12px; display: none; }
          .note { margin-top: 8px; font-size: 10px; color: #64748b; }
        </style>
        <div class="box">
          <p class="title">§ 14a EnWG Netzentgelt-Rechner (Preview)</p>
          <p class="sub">Unverbindliche Berechnung · Zero-PII · Keine Werbung</p>
          <div class="grid">
            <div><label>PLZ (DE)</label><input id="plz" value="45127" maxlength="5" /></div>
            <div><label>Jahresverbrauch (kWh)</label><input id="kwh" type="number" value="6500" min="500" /></div>
          </div>
          <div style="margin-top:8px;">
            <label>§ 14a EnWG Tarifmodul</label>
            <select id="mod">
              <option value="module_3_time_variable">Modul 3 (Zeitvariabel)</option>
              <option value="module_1_flat">Modul 1 (Pauschalreduktion)</option>
              <option value="module_2_percentage">Modul 2 (60% Prozentual)</option>
            </select>
          </div>
          <div class="checks">
            <label><input type="checkbox" id="ev" checked /> Wallbox / E-Auto</label>
            <label><input type="checkbox" id="hp" checked /> Wärmepumpe</label>
            <label><input type="checkbox" id="pv" /> PV / Speicher</label>
          </div>
          <button id="calc" type="button">Ersparnis unverbindlich berechnen</button>
          <div id="out" class="out"></div>
          <div class="note">Powered by <a href="https://iotpay.eu/enwg14a" target="_blank" rel="noopener" style="color:#38bdf8;">iotpay.eu</a> (Kostenlose Preview gemäß § 521 BGB)</div>
        </div>`;

      const outEl = shadow.getElementById("out");
      shadow.getElementById("calc").addEventListener("click", async () => {
        outEl.style.display = "block";
        outEl.textContent = "Berechne § 14a EnWG Vorschau...";
        try {
          const payload = {
            country_code: "DE",
            postal_code: shadow.getElementById("plz").value.trim(),
            annual_consumption_kwh: Number(shadow.getElementById("kwh").value || 4500),
            controllable_device_enwg14a: true,
            grid_module_14a: shadow.getElementById("mod").value,
            assets: {
              has_ev: shadow.getElementById("ev").checked,
              has_heat_pump: shadow.getElementById("hp").checked,
              has_pv_or_battery: shadow.getElementById("pv").checked
            }
          };
          const res = await fetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
          });
          const vc = await res.json();
          const subj = vc.credentialSubject || {};
          const savings = subj.estimatedAnnualSavingsEur ?? subj.enwg14a?.estimatedAnnualSavingsEur ?? "–";
          const vnb = subj.dsoName || subj.gridOperator?.name || "Lokaler VNB";
          outEl.textContent = `VNB: ${vnb} · Geschätzte Entlastung: ${savings} €/Jahr (Unverbindlich, Ed25519 signiert)`;
        } catch (err) {
          outEl.textContent = "Fehler beim Abruf: " + String(err);
        }
      });
    }
  }
  window.customElements.define("iotpay-enwg14a-widget", IotpayEnwg14aWidget);
})();
