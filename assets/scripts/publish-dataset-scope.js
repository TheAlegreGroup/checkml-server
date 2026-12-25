
(result, currentRequest) => {
    if (!result || result.request !== currentRequest) return Array(2).fill({__type__: "update"});
    return result.controls;
}
