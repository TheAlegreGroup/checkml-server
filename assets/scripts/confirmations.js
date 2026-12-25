
() => {
  const root = document.querySelector(".setup-row");
  if (!root || window.__checkmlStepAccess) return;
  window.__checkmlStepAccess = true;
  const checked = (id) => Boolean(document.querySelector(`#${id} input`)?.checked);
  const emphasizeScopeCount = (id) => {
    const label = document.querySelector(`#${id} .label-text`);
    const text = label?.firstChild;
    if (text?.nodeType !== Node.TEXT_NODE) return;
    const match = text.nodeValue.match(/^(I confirm that this CSV contains )([\d,]+ (?:final descriptor column\(s\)|datapoints))([\s\S]*)$/);
    if (!match) return;
    // Retain Gradio's text node so later label/count updates still reach it.
    label.querySelectorAll("[data-checkml-confirmation-part]").forEach(node => node.remove());
    text.nodeValue = match[1];
    const count = document.createElement("strong");
    count.dataset.checkmlConfirmationPart = "";
    count.textContent = match[2];
    const explanation = document.createElement("span");
    explanation.dataset.checkmlConfirmationPart = "";
    explanation.textContent = match[3];
    label.append(count, explanation);
  };
  const setAttribute = (node, name, value) => {
    if (value === null) {
      if (node.hasAttribute(name)) node.removeAttribute(name);
    } else if (node.getAttribute(name) !== value) node.setAttribute(name, value);
  };
  const setLocked = (card, locked, label, message) => {
    if (!card) return;
    const messageId = `${card.id}-lock-message`;
    const notice = document.getElementById(messageId);
    if (notice && notice.textContent !== message) notice.textContent = message;
    if (card.classList.contains("step-locked") !== locked) card.classList.toggle("step-locked", locked);
    setAttribute(card, "role", "group");
    setAttribute(card, "aria-label", label);
    setAttribute(card, "aria-disabled", locked ? "true" : null);
    setAttribute(card, "aria-describedby", locked ? messageId : null);
    setAttribute(card, "tabindex", locked ? "0" : null);
    setAttribute(card, "title", locked ? message : null);
    // Keep the explanation reachable while excluding blocked controls from
    // both pointer and keyboard interaction. Gradio still owns their values.
    for (const child of card.children) {
      if (!child.matches(".section-title, .step-lock-guidance") && child.inert !== locked) child.inert = locked;
    }
  };
  const refresh = () => {
    emphasizeScopeCount("descriptor-scope-confirmation");
    emphasizeScopeCount("datapoint-scope-confirmation");
    const target = document.querySelector("#target-column input");
    const setupLocked = !target || target.disabled || target.getAttribute("aria-disabled") === "true";
    setLocked(document.getElementById("evaluation-setup"), setupLocked, "2 · Evaluation setup",
      "Upload a valid CSV in step 1 · Dataset to unlock evaluation setup.");
    const hasScope = Boolean(document.querySelector(".descriptor-scope-needed") && document.querySelector(".datapoint-scope-needed"));
    const missingColumns = [];
    if (!target?.value.trim()) missingColumns.push("Target column");
    if (!document.querySelector("#names-column input")?.value.trim()) missingColumns.push("Name / ID column");
    if (!document.querySelector('#problem-type input:checked')) missingColumns.push("Problem type");
    const typeConfirmationNeeded = document.querySelector("#problem-type-warning .problem-type-needed") && !checked("problem-type-confirmation");
    const setupPassed = Boolean(document.querySelector("#setup-status .input-status-panel.pass"));
    const missing = [];
    if (!checked("descriptor-scope-confirmation")) missing.push("the final model descriptors");
    if (!checked("datapoint-scope-confirmation")) missing.push("the complete dataset");
    if (document.querySelector("#user-split-warning .user-split-needed") && !checked("user-split-confirmation")) {
      missing.push("user-defined data splits and no CheckML scores");
    }
    let message = "";
    if (setupLocked) {
      message = "Upload a valid CSV in step 1 · Dataset, then tick the required confirmation boxes under Dataset checks.";
    } else if (missingColumns.length) {
      const choices = missingColumns.length > 1 ? `${missingColumns.slice(0, -1).join(", ")} and ${missingColumns.at(-1)}` : missingColumns[0];
      message = `Select ${choices} in step 2 · Evaluation setup, then tick the required confirmation boxes under Dataset checks.`;
    } else if (typeConfirmationNeeded) {
      message = "In step 2 · Evaluation setup, tick the confirmation box for the selected problem type, or choose another problem type.";
    } else if (!setupPassed) {
      message = "Complete the input checks in step 2 · Evaluation setup. Fix any reported issues with the column selections and problem type before configuring the model.";
    } else if (missing.length) {
      const items = missing.length === 1 ? missing[0] : `${missing.slice(0, -1).join(", ")} and ${missing.at(-1)}`;
      message = `In step 1 · Dataset checks, tick the confirmation ${missing.length === 1 ? "box" : "boxes"} for ${items} to unlock model configuration.`;
    }
    setLocked(document.getElementById("model-configuration"), setupLocked || missingColumns.length > 0 || !hasScope || !setupPassed || typeConfirmationNeeded || missing.length > 0,
      "3 · Model configuration", message);
  };
  root.addEventListener("change", (event) => {
    if (event.target.closest("#target-column, #names-column, #problem-type, #problem-type-confirmation, #descriptor-scope-confirmation, #datapoint-scope-confirmation, #user-split-confirmation")) {
      refresh();
    }
  });
  const watched = "#target-column, #names-column, #problem-type, #setup-status, #problem-type-warning, #problem-type-confirmation, #descriptor-scope-warning, #descriptor-scope-confirmation, #datapoint-scope-warning, #datapoint-scope-confirmation, #user-split-warning, #user-split-confirmation";
  let pending = false;
  new MutationObserver((records) => {
    const relevant = records.some((record) => (record.target.nodeType === Node.ELEMENT_NODE ? record.target : record.target.parentElement)?.closest(watched)
      || [...record.addedNodes, ...record.removedNodes].some((node) => node.matches?.(watched) || node.querySelector?.(watched)));
    if (!relevant || pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; refresh(); });
  }).observe(root, {childList: true, characterData: true, subtree: true, attributes: true,
    attributeFilter: ["disabled", "aria-disabled", "checked", "class", "hidden"]});
  refresh();
}
