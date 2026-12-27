"""Tileable mill marks and the laminated optics insert, generated at build time."""

import io
import sys
import struct
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

def emit(rgb):
    buffer = io.BytesIO()
    Image.fromarray(np.clip(np.round(rgb), 0, 255).astype('uint8')).save(buffer, 'PNG')
    data = buffer.getvalue()
    sys.stdout.buffer.write(struct.pack('<I', len(data)) + data)

def hardware():
    rng = np.random.default_rng(5773)
    def field(s):
        f = gaussian_filter(rng.standard_normal((512,512)), s, mode="wrap")
        return f / f.std()
    low, medium, grit, brushed = field(17), field(4), field(.72), field((.53, 15))
    pits = np.clip(.54 * medium + .84 * grit - 1.95, 0., 1.)
    spots = np.clip(-.5 * low + medium * .7 - 1.2, 0, 1)
    value = 218 + 7*low + 6*medium + 6*grit + 4*brushed + 35*pits - 27*spots
    emit(np.stack([value + 7*spots, value, value-13*spots],axis=2))
    rough = 204 + 13*low + 16*medium + 12*brushed + 12*grit - 54*pits + 25*spots
    emit(np.stack([255-15*spots,rough,253-31*spots], axis=2))

def optics():
    # Depth-dependent absorption with a dark seal, smoked upper sun strip,
    # and separate seals on the three panes. All dimensions are local.
    y,x = np.mgrid[1:-1:256j,-1:1:1024j]
    d = np.minimum((1-np.abs(x))*4, 1-np.abs(y))
    d = np.minimum(d, np.abs(np.abs(x)-.531)*4)
    edge = .18+.82*np.clip(d/.26,0,1)**.75
    glass = (.52-.29*y+.08*np.cos(2*x)) * edge
    line = np.exp(-((y-.68)/.035)**2)*edge
    laminate = .5+.5*np.cos(24*x-1.4*y)
    flare = (np.exp(-((x+.66-.07*y)/.094)**2) + .33*np.exp(-((x+.51-.07*y)/.029)**2))
    emit(np.stack([208*glass+20*line+10*laminate+28*flare,
                   87*glass+62*line+6*laminate+32*flare,
                   72*glass+44*line+9*laminate+34*flare],axis=2))

if __name__=='__main__':
    hardware()
    optics()
