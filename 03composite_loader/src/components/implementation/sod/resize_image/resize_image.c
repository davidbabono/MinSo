/*
 * Programming introduction with the SOD Embedded Image Processing API.
 * Copyright (C) PixLab | Symisc Systems, https://sod.pixlab.io
 */
/*
* Compile this file together with the SOD embedded source code to generate
* the executable. For example:
*
*  gcc sod.c resize_image.c -lm -Ofast -march=native -Wall -std=c99 -o sod_img_proc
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
#include <patina.h>
#include <arpa/inet.h>
#include <netmgr.h>
#include <netshmem.h>
#include "sod.h"
#include "image_gray_float_array.h"  // Include the generated float array

#define MAX_IMG_SZ (1024*1024) //1MB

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

patina_chan_t   cid;
patina_chan_t   cid2;
patina_chan_r_t rid;
patina_chan_r_t rid2;
patina_chan_s_t sid;
patina_chan_s_t sid2;

typedef unsigned int cycles_32_t;
#define DATA_WORDS 2

/*
* Resize an image (Minify) to half its original size.
*/
int main(void)
{
	//	struct stat stbf;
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
		//puts("Cannot load input image..exiting");
		printc("Error loading input\n");
		return -1;
	}
	/* Resize to half its original size  */
	int newWidth  = imgIn.w / 2;
	int newHeight = imgIn.h / 2;
	
	sod_img rot = sod_resize_image(imgIn, newWidth, newHeight);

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

	data_len = sizeof(rot.data);
	/* we use comp id as UDP port, representing tenant id */
	assert(compid < (1 << 16));
	port	= (u16_t)compid;

	printc("tenant id:%d\n", port);
	ret = netmgr_udp_bind(ip, port);
	assert(ret == NETMGR_OK);

	tx_obj = shm_bm_alloc_net_pkt_buf(netshmem_get_shm(), &objid);
	assert(tx_obj);

	// Copy the test data into the shared memory buffer
	memcpy(netshmem_get_data_buf(tx_obj), rot.data, data_len);

	// Send the data over UDP
	netmgr_udp_shmem_write(objid, netshmem_get_data_offset(), data_len, remote_addr, remote_port);

	// Free the transmit buffer after sending
	shm_bm_free_net_pkt_buf(tx_obj);

	printc("Running benchmark image rotate, exiting main thread...%lx, %lx, %lx, %lx\n", sid, rid, sid2, rid2 );
	return 0;
}
