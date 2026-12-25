
(...selection) => {
    const skip = {__type__: "update"};
    const signature = JSON.stringify(selection);
    if (window.__checkmlValidationSelection === signature) return [skip, skip, skip, skip];
    window.__checkmlValidationSelection = signature;
    const [csv, target, names, type, source, typeConfirmed,
        descriptorsConfirmed, entriesConfirmed, paramsFile, estimator, parameters, version, catalogKey, userSplitConfirmed, selectionReportingConfirmed] = selection;
    const inputsSignature = JSON.stringify([csv, target, names, type]);
    const inputsChanged = window.__checkmlValidationInputs !== inputsSignature;
    window.__checkmlValidationInputs = inputsSignature;
    const snapshot = [target, names, type, source, typeConfirmed,
        descriptorsConfirmed, entriesConfirmed, estimator, parameters, version, catalogKey, userSplitConfirmed, selectionReportingConfirmed];
    window.__checkmlValidationRevision = (window.__checkmlValidationRevision || 0) + 1;
    const request = String(window.__checkmlValidationRevision);
    const checking = '<div class="input-status-panel info" role="status">'
        + '<div class="input-status-title">Checking current inputs...</div>'
        + '<p>Evaluation is disabled while the dataset and model settings are checked.</p></div>';
    // The upload inspector owns rejection/loading text until it enables the
    // column controls. A partial selection must not erase that explanation.
    const loaded = document.querySelector("#target-column input:not(:disabled)");
    // Only dataset/role/problem changes replace the step 2 check. Model and
    // confirmation edits still disable evaluation while preserving that check,
    // so the controls needed to correct a model setting remain available.
    return [snapshot, request, csv && loaded && inputsChanged ? checking : skip, {__type__: "update", interactive: false}];
}
