// Address of a model file. The version changes with the content, so a browser never mixes files of two releases from its cache.
/* global __MODEL_VERSION__ */
export const model = (file) => `./model/${file}?v=${__MODEL_VERSION__}`;
