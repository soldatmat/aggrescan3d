# -*- coding: utf-8 -*-

from bokeh.plotting import figure, output_file, ColumnDataSource, save
from bokeh.models import HoverTool, FactorRange
from bokeh.models.glyphs import Line
from bokeh.resources import INLINE
from bokeh.util.string import encode_utf8
from bokeh.embed import components

aa_dict_F = {'A': 'alanine', 'R': 'arginine', 'N': 'asparagine',
             'D': 'aspartic acid', 'C': 'cysteine', 'E': 'glutamic acid',
             'Q': 'glutamine', 'G': 'glycine', 'H': 'histidine',
             'I': 'isoleucine', 'L': 'leucine', 'K': 'lysine',
             'M': 'methionine', 'F': 'phenylalanine', 'P': 'proline',
             'S': 'serine', 'T': 'threonine', 'W': 'tryptophan',
             'Y': 'tyrosine', 'V': 'valine', 'X': 'unknown'}


def create_plot(csv_address, model):
    x, y, chain, name, index, status = [], [], [], [], [], []
    with open(csv_address, 'r') as f:
        f.readline()    # skip the initial line with labels
        for line in f:
            a = line.strip().split(',')
            # a goes as follows: model name, chain, index, one letter code, aggrescan score
            x.append(("Chain %s" % a[1], a[2]+a[1]))
            y.append(float(a[-1]))
            name.append(aa_dict_F[a[-2]])
            index.append(a[2])
            chain.append(a[1])
            status.append('Soluble' if float(a[-1]) <= 0 else 'Aggregation prone')
    source = ColumnDataSource(data=dict(
        x=x,
        y=y,
        line_y=[0 for i in range(len(x))],
        name=name,
        index=index,
        status=status,
        chain=chain
    ))

    # @ means they will get assigned in order from the data defined above, names means it will only display there
    hover = HoverTool(tooltips=[
        ("Chain", "@chain"),
        ("Residue name", "@name"),
        ("Residue index", "@index"),
        ("Prediction", "@status")],
        mode='vline',
        names=["line"])

    # TODO maybe get the underlying DOM in job_info and adjust the size to that, rather than keeping it static but it wouldnt be perfect either
    # Creeates the plot, adds the tools, and creates the x axis with major tick names, and then chain names below
    p = figure(plot_width=1150, plot_height=600, tools=[hover, 'box_zoom,pan,reset,save'],
               title="Aggrescan3D score based on residue for %s. Mouse over the plot to see residue's details" % model,
               x_range=FactorRange(*x), toolbar_location="below")

    p.xaxis.major_tick_line_color = None  # turn off x-axis major ticks
    p.xaxis.minor_tick_line_color = None  # turn off x-axis minor ticks
    p.yaxis.minor_tick_line_color = None  # turn off x-axis minor ticks
    p.xaxis.major_label_text_font_size = '0pt'  # turn off x-axis tick labels, it keeps the chain names though
    p.xgrid.grid_line_color = None  # turn off the grid
    p.ygrid.grid_line_color = None
    p.line('x', 'y', source=source, name="line")    # the main plot
    glyph = Line(x="x", y="line_y", line_color="#f46d43", line_width=2, line_alpha=0.3)  # small line to help find aggregation prone residues
    p.add_glyph(source, glyph)  # actually draw the line on the figure
    script, div = components(p)

    return script, div
