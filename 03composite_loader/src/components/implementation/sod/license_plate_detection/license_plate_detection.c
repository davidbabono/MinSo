/*
 * Programming introduction with the SOD Embedded Image Processing API.
 * Copyright (C) PixLab | Symisc Systems, https://sod.pixlab.io
 */
/*
* Compile this file together with the SOD embedded source code to generate
* the executable. For example:
*
*  gcc sod.c license_plate_detection.c -lm -Ofast -march=native -Wall -std=c99 -o sod_img_proc
*  
* Under Microsoft Visual Studio (>= 2015), just drop `sod.c` and its accompanying
* header files on your source tree and you're done. If you have any trouble
* integrating SOD in your project, please submit a support request at:
* https://sod.pixlab.io/support.html
*/
/*
* This simple program is a quick introduction on how to embed and start
* experimenting with SOD without having to do a lot of tedious
* reading and configuration.
*
* Make sure you have the latest release of SOD from:
*  https://pixlab.io/downloads
* The SOD Embedded C/C++ documentation is available at:
*  https://sod.pixlab.io/api.html
*/
#include <sys/stat.h>
#include <sys/types.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <arpa/inet.h>
#include <netmgr.h>
#include <netshmem.h>
#include "sod.h"
#include "image_gray_float_array.h"
#include <patina.h>

patina_chan_t   cid;
patina_chan_t   cid2;
patina_chan_r_t rid;
patina_chan_r_t rid2;
patina_chan_s_t sid;
patina_chan_s_t sid2;

typedef unsigned int cycles_32_t;
#define DATA_WORDS 2


void
cos_init(void)
{
	shm_bm_objid_t objid;
	struct netshmem_pkt_buf *obj;

	/* create current component's shmem */
	netshmem_create();

	netmgr_shmem_map(netshmem_get_shm_id());

	printc("Benchmark for the sync_lock_hi .\n");
}
/*
* Frontal License Plate detection without deep-learning. Only image processing code.
*/
static int filter_cb(int width, int height)
{
	/* A filter callback invoked by the blob routine each time
	* a potential blob region is identified.
	* We use the `width` and `height` parameters supplied
	* to discard regions of non interest (i.e. too big or too small).
	*/
	if ((width > 300 && height > 200) || width < 45 || height < 45) {
		/* Ignore small or big boxes (You should take in consideration
		* U.S plate size here and adjust accordingly).
		*/
		return 0; /* Discarded region */
	}
	return 1; /* Accepted region */
}

#define MAX_IMG_SIZE (1024*1024)

int main(void)
{
    int img_width = 256;   // Set width of your image
    int img_height = 256;  // Set height of your image
    int img_channels = 1;  // Grayscale

    // Create sod_img structure
    sod_img imgIn;
    imgIn.w = img_width;
    imgIn.h = img_height;
    imgIn.c = img_channels;
    imgIn.data = img;  // Directly use the float array
	if (imgIn.data == 0) {
		/* Invalid path, unsupported format, memory failure, etc. */
		printc("Cannot load input image..exiting");
		return 0;
	}
	/* A full color copy of the input image so we can draw rose boxes
	 * marking the plate in question if any.
	 */
	//sod_img imgCopy = sod_img_load_color(zInput);
	sod_img imgCopy;
    imgCopy.w = img_width;
    imgCopy.h = img_height;
    imgCopy.c = img_channels;
    imgCopy.data = img;  // Directly use the float array
	/* Obtain a binary image first */
	sod_img binImg = sod_threshold_image(imgIn, 0.5);
	/* 
	 * Perform Canny edge detection next which is a mandatory step 
	 */
	sod_img cannyImg = sod_canny_edge_image(binImg, 1/* Reduce noise */);
	/*
	 * Dilate the image say 12 times but you should experiment
	 * with different values for best results which depend
	 * on the quality of the input image/frame. */
	sod_img dilImg = sod_dilate_image(cannyImg, 12);
	/* Perform connected component labeling or blob detection
	 * now on the binary, canny edged, Gaussian noise reduced and
	 * finally dilated image using our filter callback that should
	 * discard small or large rectangle areas.
	 */
	sod_box *box = 0;
	int i, nbox;
	sod_image_find_blobs(dilImg, &box, &nbox, filter_cb);
	/* Draw a box on each potential plate coordinates */
	for (i = 0; i < nbox; i++) {
		sod_image_draw_bbox_width(imgCopy, box[i], 5, 255., 0, 225.); // rose box
	}
	sod_image_blob_boxes_release(box);

	cid  = patina_channel_create(sizeof(cycles_32_t), DATA_WORDS, 0, CHAN_DEFAULT);
	cid2 = patina_channel_create(sizeof(cycles_32_t), DATA_WORDS, 0, CHAN_DEFAULT);

	printc("Initializing end points\n");

	sid  = patina_channel_get_send(cid);
	rid  = patina_channel_get_recv(cid);
	sid2 = patina_channel_get_send(cid2);
	rid2 = patina_channel_get_recv(cid2);
	int ret;
	u32_t ip;
	compid_t compid;
	u16_t port;
	shm_bm_objid_t objid;
	struct netshmem_pkt_buf *rx_obj;
	struct netshmem_pkt_buf *tx_obj;
	char *data;
	u16_t data_offset, data_len;
	u16_t remote_port;
	u32_t remote_addr;

	ret = 0;
	ip = inet_addr("10.10.1.2");
	compid = cos_compid();

    remote_addr = inet_addr("10.10.1.1"); // Example remote IP
    remote_port = 12345; 

	data_len = sizeof(cannyImg.data);
	/* we use comp id as UDP port, representing tenant id */
	assert(compid < (1 << 16));
	port	= (u16_t)compid;

	printc("tenant id:%d\n", port);
	ret = netmgr_udp_bind(ip, port);
	assert(ret == NETMGR_OK);

	tx_obj = shm_bm_alloc_net_pkt_buf(netshmem_get_shm(), &objid);
	assert(tx_obj);

	// Copy the test data into the shared memory buffer
	memcpy(netshmem_get_data_buf(tx_obj), cannyImg.data, data_len);

	// Send the data over UDP
	netmgr_udp_shmem_write(objid, netshmem_get_data_offset(), data_len, remote_addr, remote_port);

	// Free the transmit buffer after sending
	shm_bm_free_net_pkt_buf(tx_obj);

	printc("Running benchmark image rotate, exiting main thread...%lx, %lx, %lx, %lx\n", sid, rid, sid2, rid2 );
	return 0;
}
