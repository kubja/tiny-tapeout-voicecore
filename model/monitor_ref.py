"""Integer reference. A new instance starts a clean acquisition interval."""
def sat(v, n):
    return max(-(1 << (n-1)), min((1 << (n-1))-1, v))

def pack_energy(e):
    shift = max(0, e.bit_length()-11)
    return (shift << 11) | (e >> shift)

class Monitor:
    def __init__(self):
        self.dc = 0
        self.low = [0]*3
        self.sign = 0
        self.n = 0
        self.fields = [0]*9
        self.saturated = False

    def sample(self, r):
        assert -32768 <= r <= 32767
        self.dc += ((r << 6)-self.dc) >> 8
        h = sat(r-(self.dc >> 6), 16)
        self.saturated |= h != r-(self.dc >> 6)
        x = h >> 4
        q = x << 4
        d = [q-v for v in self.low]
        self.low[0] += d[0] >> 3
        self.low[1] += (d[1] >> 2)+(d[1] >> 4)
        self.low[2] += (d[2] >> 1)+(d[2] >> 3)
        bands = [(b-a) >> 4 for a,b in zip([0]+self.low, self.low+[q])]
        self.saturated |= any(v != sat(v,12) for v in bands)
        f = self.fields
        f[0] = max(f[0], abs(r))
        f[1] += abs(r) >= 32512
        sign = (h>0)-(h<0)
        f[2] += bool(sign and self.sign and sign != self.sign)
        self.sign = sign or self.sign
        f[3] += abs(h)
        for i,v in enumerate([x]+bands):
            f[4+i] += sat(v,12)**2
        self.n += 1
        if self.n == 320:
            result = (tuple(f), self.saturated)
            self.n, self.fields, self.saturated = 0, [0]*9, False
            return result

class MagnitudeProfile:
    """Format 3. Filter states in signed Q8.0 with DC stored in Q8.8."""
    def __init__(self):
        self.dc = self.a = self.b = self.sign = self.n = 0
        self.fields = [0]*6

    def sample(self, r):
        x = r >> 8
        h = x - (self.dc >> 8)
        self.dc += h
        self.a += (h-self.a) >> 3
        self.b += (h-self.b) >> 1
        f = self.fields
        f[0] = max(f[0], abs(r))
        f[1] += abs(r) >= 32512
        sign = (h>0)-(h<0)
        f[2] += bool(sign and self.sign and sign != self.sign)
        self.sign = sign or self.sign
        for i,v in enumerate((self.a,self.b-self.a,h-self.b)):
            f[3+i] += abs(v)
        self.n += 1
        if self.n == 320:
            self.n, self.fields = 0, [0]*6
            return tuple(f)

class TwoBand:
    """Format 4. Complementary two-tap filters on a DC-blocked signal."""
    def __init__(self):
        self.dc = self.prev = self.sign = self.n = 0
        self.fields = [0]*5

    def sample(self, r):
        h = min(127, (r + 128) >> 8) - (self.dc >> 8)
        self.dc += h
        f = self.fields
        f[0] = max(f[0], abs(r))
        f[1] += abs(r) >= 32512
        sign = (h>0)-(h<0)
        f[2] += bool(sign and self.sign and sign != self.sign)
        self.sign = sign or self.sign
        # Accumulate twice the magnitude: no rounding in either FIR branch.
        f[3] += abs(h+self.prev)
        f[4] += abs(h-self.prev)
        self.prev = h
        self.n += 1
        if self.n == 320:
            self.n, self.fields = 0, [0]*5
            return (*f[:3],f[3] >> 5,f[4] >> 5)
