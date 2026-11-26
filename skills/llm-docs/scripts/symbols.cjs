const fs = require('node:fs');

const compiler = process.argv[2] || 'typescript';
let ts;
try {
  ts = require(compiler);
} catch (error) {
  console.error(`cannot load TypeScript compiler (${compiler}): ${error.message}`);
  process.exit(1);
}

function propertyName(node) {
  if (!node) return;
  if (ts.isComputedPropertyName(node)) node = node.expression;
  else if (ts.isIdentifier(node) || ts.isPrivateIdentifier(node)) return node.text;
  if (ts.isStringLiteralLike(node) || ts.isNumericLiteral(node)) return node.text;
}

function assignmentName(node) {
  if (ts.isIdentifier(node)) return node.text;
  if (ts.isPropertyAccessExpression(node)) {
    const head = assignmentName(node.expression);
    if (head) return `${head}.${node.name.text}`;
  }
}

function binding(node) {
  let parent = node.parent;
  while (parent && (
    ts.isParenthesizedExpression(parent) || ts.isAsExpression(parent) ||
    ts.isSatisfiesExpression?.(parent) || ts.isNonNullExpression(parent) ||
    ts.isTypeAssertionExpression(parent)
  )) {
    node = parent;
    parent = node.parent;
  }
  if (!parent) return;
  if (parent.initializer === node && (
    ts.isVariableDeclaration(parent) || ts.isPropertyAssignment(parent) ||
    ts.isPropertyDeclaration(parent)
  )) return { name: propertyName(parent.name), start: parent, method: ts.isPropertyDeclaration(parent) };
  if (ts.isBinaryExpression(parent) && parent.right === node &&
      parent.operatorToken.kind === ts.SyntaxKind.EqualsToken) {
    return { name: assignmentName(parent.left), start: parent };
  }
}

const kinds = new Map([
  [ts.SyntaxKind.ClassDeclaration, 'class'],
  [ts.SyntaxKind.FunctionDeclaration, 'function'],
  [ts.SyntaxKind.MethodDeclaration, 'method'],
  [ts.SyntaxKind.MethodSignature, 'method'],
  [ts.SyntaxKind.Constructor, 'method'],
  [ts.SyntaxKind.GetAccessor, 'method'],
  [ts.SyntaxKind.SetAccessor, 'method'],
  [ts.SyntaxKind.ModuleDeclaration, 'module'],
  [ts.SyntaxKind.InterfaceDeclaration, 'interface'],
  [ts.SyntaxKind.TypeAliasDeclaration, 'type'],
  [ts.SyntaxKind.EnumDeclaration, 'enum'],
]);

function extract(path, text, rows) {
  const file = ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true);
  if (file.parseDiagnostics.length) {
    const error = file.parseDiagnostics[0];
    const { line, character } = file.getLineAndCharacterOfPosition(error.start ?? 0);
    console.error(`${path}:${line + 1}:${character + 1}: TypeScript syntax error TS${error.code}: ${ts.flattenDiagnosticMessageText(error.messageText, '\n')}`);
    process.exit(1);
  }

  function visit(node, scope) {
    let kind = kinds.get(node.kind);
    let name;
    let start = node;
    if (kind) {
      name = propertyName(node.name);
      if (ts.isConstructorDeclaration(node)) name = 'constructor';
      if (!name && node.modifiers?.some(modifier => modifier.kind === ts.SyntaxKind.DefaultKeyword)) {
        name = 'default';
      }
    } else if (ts.isClassExpression(node) || ts.isFunctionExpression(node) || ts.isArrowFunction(node)) {
      const owner = binding(node);
      name = owner?.name ?? propertyName(node.name);
      start = owner?.name !== undefined ? owner.start : node;
      kind = ts.isClassExpression(node) ? 'class' : owner?.method ? 'method' : 'function';
    } else if (ts.isObjectLiteralExpression(node)) {
      name = binding(node)?.name;
    }
    if (name !== undefined) {
      scope = scope ? `${scope}.${name}` : name;
      if (kind) {
        const { line } = file.getLineAndCharacterOfPosition(start.getStart(file));
        rows.push([kind, scope, path, line + 1]);
      }
    }
    ts.forEachChild(node, child => visit(child, scope));
  }

  visit(file, '');
}

const rows = [];
for (const [path, text] of Object.entries(JSON.parse(fs.readFileSync(0, 'utf8')))) {
  extract(path, text, rows);
}
console.log(JSON.stringify({ version: ts.version, declarations: rows }));
