const catalog = document.querySelector("#catalog");
const catalogStatus = document.querySelector("#catalog-status");
const dialog = document.querySelector("#order-dialog");
const form = dialog.querySelector("form");
const quantity = document.querySelector("#quantity");
const status = document.querySelector("#order-status");
const total = document.querySelector("#total");
const submit = document.querySelector("#submit-order");
const close = document.querySelector("#close-order");
const currency = new Intl.NumberFormat("es", { style: "currency", currency: "USD" });

let selectedWine;
let pendingOrder;
let submitting = false;

function formatPrice(cents) {
    return currency.format(cents / 100);
}

function updateTotal() {
    total.textContent = quantity.value && quantity.validity.valid
        ? `Total: ${formatPrice(selectedWine.price_cents * quantity.valueAsNumber)}`
        : "";
}

function openOrder(wine) {
    selectedWine = wine;
    form.reset();
    status.textContent = "";
    submit.disabled = false;
    quantity.disabled = false;
    document.querySelector("#selected-wine").textContent = wine.name;
    updateTotal();
    dialog.showModal();
}

async function loadCatalog() {
    try {
        const response = await fetch("/api/wines");
        if (!response.ok) throw new Error();
        for (const wine of await response.json()) {
            const card = document.createElement("article");
            const photo = document.createElement("img");
            photo.src = `/static/${wine.image}`;
            photo.alt = wine.name;
            const title = document.createElement("h3");
            title.textContent = wine.name;
            const price = document.createElement("p");
            price.textContent = formatPrice(wine.price_cents);
            const buy = document.createElement("button");
            buy.type = "button";
            buy.textContent = "Comprar";
            buy.setAttribute("aria-label", `Comprar ${wine.name}`);
            buy.addEventListener("click", () => openOrder(wine));
            card.append(photo, title, price, buy);
            catalog.append(card);
        }
        catalogStatus.textContent = "";
    } catch {
        catalogStatus.textContent = "No pudimos cargar el catálogo. Recarga la página para reintentar.";
    }
}

quantity.addEventListener("input", updateTotal);
close.addEventListener("click", () => dialog.close());
dialog.addEventListener("cancel", (event) => {
    if (submitting) event.preventDefault();
});

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submitting || !form.reportValidity()) return;

    const wineId = selectedWine.id;
    const count = quantity.valueAsNumber;
    submitting = true;
    submit.disabled = close.disabled = quantity.disabled = true;
    status.textContent = "Registrando pedido…";
    try {
        if (pendingOrder?.wine_id !== wineId || pendingOrder.quantity !== count) {
            pendingOrder = { request_id: crypto.randomUUID(), wine_id: wineId, quantity: count };
        }
        const response = await fetch("/api/orders", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(pendingOrder),
            signal: AbortSignal.timeout(10000),
        });
        if (!response.ok) throw new Error();
        const order = await response.json();
        status.textContent = `Pedido registrado por ${formatPrice(order.total_cents)}. Referencia: ${order.request_id}`;
        pendingOrder = undefined;
    } catch {
        status.textContent = "No pudimos confirmar el pedido. Intenta de nuevo.";
        submit.disabled = quantity.disabled = false;
    } finally {
        submitting = close.disabled = false;
    }
});

loadCatalog();
