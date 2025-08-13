import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore

class ForceVisualizer:
    def __init__(self, buffer_size=200, update_interval=30):
        """
        init the real-time force visualizer
        :param buffer_size: data buffer size (default to keep 200 historical points)
        :param update_interval: interface refresh interval (milliseconds)
        """
        self.app = pg.mkQApp()
        self.win = pg.GraphicsLayoutWidget(title="ATI mini85 六维力实时监控")
        self.win.resize(1200, 800)
        
        # 6 subplots
        self.plots = [self.win.addPlot(row=i, col=0, title=name) 
                     for i, name in enumerate(['Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz'])]
        self.curves = [p.plot(pen=pg.intColor(i)) for i, p in enumerate(self.plots)]
        
        # Create a single plot for all channels
        # self.plot = self.win.addPlot(title="6D Force Data")
        # # # self.curves = [self.plot.plot(pen=pg.intColor(i)) for i in range(6)]  # Create one curve for each channel
        
        # self.plot.addLegend() # legend
        # channel_names = ['Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz']
        # self.curves = []
        # for i in range(6):
        #     curve = self.plot.plot(pen=pg.intColor(i), name = channel_names[i])
        #     self.curves.append(curve)

        # initialize data buffer
        self.buffer_size = buffer_size
        self.data_buffers = [np.zeros(buffer_size) for _ in range(6)]
        
        # setup a timer for interface update
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update)
        self.timer.start(update_interval)
    
    def update_buffers(self, new_forces):
        """
        Update the data buffer with new forces
        :param new_forces: new 6D force data (shape [N,6])
        """
        for i in range(6):
            # Update the data buffer
            self.data_buffers[i] = np.roll(self.data_buffers[i], -len(new_forces))
            self.data_buffers[i][-len(new_forces):] = new_forces[:, i]
    
    def update(self):
        """Update the interface with new data"""
        for i in range(6):
            self.curves[i].setData(self.data_buffers[i])
    
    def run(self):
        """Run the visualization interface"""
        self.win.show()
        self.app.exec()

# 测试数据
test_data = np.array([
    [1, 2, 3, 4, 5, 6],  # Fx
    [7, 8, 9, 10, 11, 12],  # Fy
    [13, 14, 15, 16, 17, 18],  # Fz
    [19, 20, 21, 22, 23, 24],  # Mx
    [25, 26, 27, 28, 29, 30],  # My
    [31, 32, 33, 34, 35, 36]  # Mz
]).T  # 转置为 [N, 6]

# visualizer = ForceVisualizer()
# visualizer.update_buffers(test_data)
# visualizer.run()