
(...selection) => {
    window.__checkmlScopeRevision = (window.__checkmlScopeRevision || 0) + 1;
    const request = String(window.__checkmlScopeRevision);
    // Only the problem-type acknowledgement depends on these selections.
    const reset = {__type__: "update", value: false};
    return [{request, selection}, request, "", reset];
}
