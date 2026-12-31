import assert from 'node:assert/strict';
export function expect(x){
 return {
 toBe:y=>assert.strictEqual(x,y),
 toBeNull:()=>assert.strictEqual(x,null),
 toBeUndefined:()=>assert.strictEqual(x,undefined),
 toContain:y=>assert.ok(x.includes(y),JSON.stringify([x,y])),
 not:{toContain:y=>assert.ok(!x.includes(y))},
 toHaveLength:y=>assert.equal(x.length,y),
 toBeInstanceOf:y=>assert.ok(x instanceof y),
 toEqual:y=>assert.deepStrictEqual(x,y),
 toMatchObject:y=>assert.partialDeepStrictEqual(x,y),
 toThrow:y=>assert.throws(x,y),
 rejects:{toBeInstanceOf:y=>assert.rejects(x,y),toThrow:y=>assert.rejects(x,e=>e.message.includes(y))}
 };
}
