import '@testing-library/jest-dom';

// Mock window.matchMedia for components that use media queries
window.matchMedia = window.matchMedia || function() {
  return {
    matches: false,
    addListener: function() {},
    removeListener: function() {}
  };
};
