/* Pavé de saisie des lancers par zone + envoi de la manche au serveur. */

function pointsZone(zone) {
  const z = zone.toUpperCase();
  if (z === "X") return 0;
  if (z === "B") return 50;
  if (z === "25") return 25;
  const m = /^([SDT])?(\d{1,2})$/.exec(z);
  if (!m) return 0;
  const mult = { S: 1, D: 2, T: 3 }[(m[1] || "S").toUpperCase()];
  return parseInt(m[2], 10) * mult;
}

const saisie = { j1: [], j2: [] };

function renderSlots(cle) {
  const el = document.getElementById("slots-" + cle);
  el.innerHTML = "";
  saisie[cle].forEach((z) => {
    const s = document.createElement("span");
    s.className = "slot";
    s.textContent = z + " (" + pointsZone(z) + ")";
    el.appendChild(s);
  });
  for (let i = saisie[cle].length; i < 3; i++) {
    const s = document.createElement("span");
    s.className = "slot vide";
    s.textContent = "—";
    el.appendChild(s);
  }
}

function initPave(paveId, cle) {
  const pave = document.getElementById(paveId);
  let mult = "S";
  pave.querySelectorAll(".mult button").forEach((btn) => {
    btn.addEventListener("click", () => {
      mult = btn.dataset.mult;
      pave.querySelectorAll(".mult button").forEach((b) => b.classList.toggle("sel", b === btn));
    });
  });
  pave.querySelectorAll(".chiffres button").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (saisie[cle].length >= 3) return;
      const num = btn.dataset.num;
      const zone = (num === "X" || num === "B" || num === "25") ? num : mult + num;
      saisie[cle].push(zone);
      renderSlots(cle);
    });
  });
  pave.querySelector(".effacer").addEventListener("click", () => {
    saisie[cle].pop();
    renderSlots(cle);
  });
  pave.querySelector(".tout-effacer").addEventListener("click", () => {
    saisie[cle] = [];
    renderSlots(cle);
  });
}

initPave("pave-j1", "j1");
initPave("pave-j2", "j2");
renderSlots("j1");
renderSlots("j2");

document.getElementById("valider-manche").addEventListener("click", async () => {
  const res = document.getElementById("resultat");
  res.textContent = "";
  const resp = await fetch("/match/" + MATCH_ID + "/manche", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lancers_j1: saisie.j1, lancers_j2: saisie.j2 }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    res.textContent = "Erreur : " + (data.erreur || resp.statusText);
    return;
  }
  location.reload();
});
