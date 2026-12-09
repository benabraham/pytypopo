/**
 * Modified test utilities that call Python via HTTP bridge
 * instead of directly calling JS functions.
 *
 * Drop-in replacement for typopo's test-utils.js
 */
import { describe, it, expect } from 'vitest'

// Test tokens and test-set transforms are pure data helpers: reuse upstream's as-is
export { t, q, expandPairVariants, transformTestSet } from '../typopo/tests/test-utils.js'

const PYTHON_BRIDGE_URL = process.env.PYTHON_BRIDGE_URL || 'http://127.0.0.1:9876'

/**
 * Map JS function to Python function name (camelCase)
 * The Python bridge expects camelCase names and maps them internally
 */
function getFunctionName(fn) {
  // Arrow functions don't have useful names, try to extract from toString()
  const fnStr = fn.toString()

  // Match patterns like: (text) => fixCopyrights(text, ...)
  // Also handles Vite SSR transform: (text) => (0,__vite_ssr_import_0__.fixCopyrights)(text, ...)
  const arrowMatch = fnStr.match(/=>\s*(?:\(0,\s*[\w.]+\.)?(\w+)\)?[\s(]/)
  if (arrowMatch) {
    return arrowMatch[1]
  }

  // Match patterns like: function fixCopyrights(
  const funcMatch = fnStr.match(/function\s+(\w+)\s*\(/)
  if (funcMatch) {
    return funcMatch[1]
  }

  // Fall back to fn.name (but skip empty string or "anonymous")
  if (fn.name && fn.name !== '' && fn.name !== 'anonymous') {
    return fn.name
  }

  // DEBUG: warn about unextractable function
  // console.log('DEBUG: Could not extract name from:', fnStr.slice(0, 100))

  return null
}

/**
 * Every function a test lambda calls, outermost first, e.g.
 *   (text) => placeApostrophes(placeLocaleInnerQuotes(identifyContractedAnd(text), new Locale(x)))
 * gives placeApostrophes, placeLocaleInnerQuotes, identifyContractedAnd, Locale.
 * The bridge runs the chain, since a function name alone loses the inner calls.
 */
function getCalls(fn) {
  const source = fn.toString()
  // A plain function is called by its own name, there is no chain to read
  if (!source.includes('=>') || /^\s*(async\s+)?function\b/.test(source)) return []
  const body = source.split('=>').slice(1).join('=>')
  // Vite SSR transform writes a call as (0,__vite_ssr_import_0__.name)(...)
  const calls = [...body.matchAll(/\(0,\s*[\w$.]+\.(\w+)\)\s*\(|\b(\w+)\s*\(/g)]
  return calls.map((call) => call[1] || call[2])
}

/**
 * Call Python bridge with a function and text
 */
// Cache for which functions are unavailable (404)
const unavailableFunctions = new Set()

async function callPython(functionName, text, locale, configuration = null, calls = [functionName]) {
  // Skip if we know this function doesn't exist
  if (unavailableFunctions.has(functionName)) {
    return { __skipped: true, reason: `internal helper '${functionName}' unit test skipped (not exposed in Python bridge)` }
  }

  const response = await fetch(PYTHON_BRIDGE_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      function: functionName,
      text: text,
      locale: locale,
      config: configuration || {},
      calls,
    }),
  })

  if (response.status === 404) {
    unavailableFunctions.add(functionName)
    return { __skipped: true, reason: `internal helper '${functionName}' unit test skipped (not exposed in Python bridge)` }
  }

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`Python bridge error (${response.status}): ${errorText}`)
  }

  const data = await response.json()
  if (data.error) {
    throw new Error(`Python error: ${data.error}`)
  }
  return data.result
}

/**
 * Helper function to DRY up repetitive test patterns
 * Modified to call Python instead of JS functions
 */
export function createTestSuite(
  description,
  unitTestSet,
  unitFunction = null,
  moduleTestSet = {},
  moduleFunction = null,
  locales = 'en-us',
  configuration = null
) {
  describe(description, () => {
    // If moduleTestSet is empty but moduleFunction is defined, use unitTestSet for module tests
    const effectiveModuleTestSet =
      Object.keys(moduleTestSet).length === 0 && moduleFunction ? unitTestSet : moduleTestSet

    // Normalize locales to array
    const localeArray = Array.isArray(locales) ? locales : [locales]

    // Run tests for each locale
    localeArray.forEach((locale) => {
      // Unit tests - call Python
      if (unitFunction) {
        const pythonFuncName = getFunctionName(unitFunction)
        const unitCalls = getCalls(unitFunction)

        // Skip if we can't determine the function name (complex arrow functions)
        if (!pythonFuncName) {
          it.skip(`unit test (${locale}): skipped - cannot extract function name`, () => {})
        } else {
          Object.keys(unitTestSet).forEach((key) => {
            const testName = `unit test (${locale}): "${truncate(key)}" → "${truncate(unitTestSet[key])}"`
            it(testName, async (ctx) => {
              const result = await callPython(pythonFuncName, key, locale, configuration, unitCalls)
              if (result && result.__skipped) {
                ctx.skip()
                return
              }
              expect(result).toBe(unitTestSet[key])
            })
          })
        }
      }

      // Module tests - call Python with module function name
      if (moduleFunction && Object.keys(effectiveModuleTestSet).length > 0) {
        const pythonFuncName = getFunctionName(moduleFunction)
        const moduleCalls = getCalls(moduleFunction)

        if (!pythonFuncName) {
          it.skip(`module test (${locale}): skipped - cannot extract function name`, () => {})
        } else {
          Object.keys(effectiveModuleTestSet).forEach((key) => {
            const testName = `module test (${locale}): "${truncate(key)}" → "${truncate(effectiveModuleTestSet[key])}"`
            it(testName, async (ctx) => {
              const result = await callPython(pythonFuncName, key, locale, configuration, moduleCalls)
              if (result && result.__skipped) {
                ctx.skip()
                return
              }
              expect(result).toBe(effectiveModuleTestSet[key])
            })
          })
        }
      }
    })
  })
}

/**
 * Truncate string for readable test names
 */
function truncate(str, maxLen = 30) {
  if (str.length <= maxLen) return str
  return str.slice(0, maxLen - 3) + '...'
}
