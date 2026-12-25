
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
  const linkSelectionGuidance = () => {
    const label = document.querySelector("#selection-reporting-confirmation .label-text");
    const text = label?.firstChild;
    if (text?.nodeType !== Node.TEXT_NODE) return;
    const phrase = "more information here";
    const index = text.nodeValue.indexOf(phrase);
    if (index < 0) return;
    const prefix = text.nodeValue.slice(0, index);
    const remainder = text.nodeValue.slice(index + phrase.length);
    label.querySelectorAll("[data-checkml-leakage-part]").forEach(node => node.remove());
    // Keep Gradio's text node so clear/re-upload updates can still reset the label.
    const boldPhrases = ["Word report", "include its sections in any publication's Supporting Information"];
    const firstBold = prefix.indexOf(boldPhrases[0]);
    text.nodeValue = firstBold < 0 ? prefix : prefix.slice(0, firstBold);
    const appendPart = (tag, content) => {
      const part = document.createElement(tag);
      part.dataset.checkmlLeakagePart = "";
      part.textContent = content;
      label.append(part);
    };
    if (firstBold >= 0) {
      let offset = firstBold;
      for (const boldPhrase of boldPhrases) {
        const start = prefix.indexOf(boldPhrase, offset);
        if (start < 0) continue;
        if (start > offset) appendPart("span", prefix.slice(offset, start));
        appendPart("strong", boldPhrase);
        offset = start + boldPhrase.length;
      }
      appendPart("span", prefix.slice(offset));
    }
    const link = document.createElement("a");
    link.dataset.checkmlLeakagePart = "";
    link.href = "https://checkml.readthedocs.io/en/latest/CheckML/checkml_data_leakage.html";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.title = "Feature selection and data leakage (opens in a new tab)";
    link.textContent = phrase;
    link.addEventListener("click", event => event.stopPropagation());
    label.append(link);
    appendPart("span", remainder);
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
    linkSelectionGuidance();
    const target = document.querySelector("#target-column input");
    const datasetLoaded = target && !target.disabled && target.getAttribute("aria-disabled") !== "true";
    const hasScope = Boolean(document.querySelector(".descriptor-scope-needed") && document.querySelector(".datapoint-scope-needed"));
    const datasetMissing = [];
    if (!checked("descriptor-scope-confirmation")) datasetMissing.push("the final model descriptors");
    if (!checked("datapoint-scope-confirmation")) datasetMissing.push("the complete dataset");
    if (!checked("selection-reporting-confirmation")) datasetMissing.push("the Word report");
    const setupLocked = !datasetLoaded || !hasScope || datasetMissing.length > 0;
    const datasetItems = datasetMissing.length === 1 ? datasetMissing[0]
      : `${datasetMissing.slice(0, -1).join(", ")} and ${datasetMissing.at(-1)}`;
    const setupMessage = !datasetLoaded || !hasScope
      ? "Upload a valid CSV in step 1 · Dataset, then tick all three confirmation boxes under Dataset checks to unlock evaluation setup."
      : datasetMissing.length ? `In step 1 · Dataset checks, tick the confirmation ${datasetMissing.length === 1 ? "box" : "boxes"} for ${datasetItems} to unlock evaluation setup.` : "";
    setLocked(document.getElementById("evaluation-setup"), setupLocked, "2 · Evaluation setup", setupMessage);
    const missingColumns = [];
    if (!target?.value.trim()) missingColumns.push("Target column");
    if (!document.querySelector("#names-column input")?.value.trim()) missingColumns.push("Name / ID column");
    if (!document.querySelector('#problem-type input:checked')) missingColumns.push("Problem type");
    const typeConfirmationNeeded = document.querySelector("#problem-type-warning .problem-type-needed") && !checked("problem-type-confirmation");
    const setupPassed = Boolean(document.querySelector("#setup-status .input-status-panel.pass"));
    const missing = [...datasetMissing];
    if (document.querySelector("#user-split-warning .user-split-needed") && !checked("user-split-confirmation")) {
      missing.push("user-defined data splits and no CheckML scores");
    }
    let message = "";
    if (setupLocked) {
      message = setupMessage;
    } else if (missingColumns.length) {
      const choices = missingColumns.length > 1 ? `${missingColumns.slice(0, -1).join(", ")} and ${missingColumns.at(-1)}` : missingColumns[0];
      message = `Select ${choices} in step 2 · Evaluation setup to unlock model configuration.`;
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
    if (event.target.closest("#target-column, #names-column, #problem-type, #problem-type-confirmation, #descriptor-scope-confirmation, #datapoint-scope-confirmation, #selection-reporting-confirmation, #user-split-confirmation")) {
      refresh();
    }
  });
  const watched = "#target-column, #names-column, #problem-type, #setup-status, #problem-type-warning, #problem-type-confirmation, #descriptor-scope-warning, #descriptor-scope-confirmation, #datapoint-scope-warning, #datapoint-scope-confirmation, #selection-reporting-confirmation, #user-split-warning, #user-split-confirmation";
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
